#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Nacos配置扫描工具
用于检测Nacos弱密码和敏感信息
"""

import argparse
import threading
import time
import json
from common.file_utils import read_csv, write_json, append_file
from common.network_utils import detect_weak_password, get_config, get_config_list
from common.sensitive_info_detector import SensitiveInfoDetector
from common.logger import get_logger

# 获取日志记录器
logger = get_logger('nacos_scanner')


def parse_arguments():
    """解析命令行参数"""
    from config import SCAN_CONFIG, OUTPUT_CONFIG
    
    parser = argparse.ArgumentParser(description='Nacos配置扫描工具')
    parser.add_argument('-f', '--file', required=True, help='资产数据CSV文件路径')
    parser.add_argument('-o', '--output', default=OUTPUT_CONFIG['sensitive_info_file'], help='敏感信息输出文件路径')
    parser.add_argument('-w', '--weak-password-file', default=OUTPUT_CONFIG['weak_password_file'], help='弱密码结果输出文件路径')
    parser.add_argument('-d', '--detect-method', choices=['regex', 'ai'], default=SCAN_CONFIG['detect_method'], help='敏感信息检测方法')
    parser.add_argument('-t', '--threads', type=int, default=SCAN_CONFIG['threads'], help='并发线程数')
    parser.add_argument('-u', '--username', default=SCAN_CONFIG['username'], help='Nacos用户名')
    parser.add_argument('-p', '--password', default=SCAN_CONFIG['password'], help='Nacos密码')
    return parser.parse_args()


class NacosScanner:
    """Nacos扫描器类"""
    
    def __init__(self, args):
        self.args = args
        self.weak_password_results = []
        self.lock = threading.Lock()
        self.sensitive_results = []
    
    def detect_weak_password_wrapper(self, host):
        """检测弱密码的线程包装函数"""
        result = detect_weak_password(host, self.args.username, self.args.password)
        if result['success']:
            with self.lock:
                self.weak_password_results.append(result)
                logger.info(f'Nacos weak password found: {host} {self.args.username}:{self.args.password}')
        else:
            if 'error' in result:
                logger.error(f'Error connecting to {host}: {result["error"]}')
            else:
                logger.debug(f'Weak password not found for {host}')
    
    def scan_weak_passwords(self, hosts):
        """扫描弱密码"""
        logger.info(f'开始扫描弱密码，使用 {self.args.threads} 个线程...')
        threads = []
        
        for host in hosts:
            while threading.active_count() > self.args.threads:
                time.sleep(0.1)
            
            t = threading.Thread(target=self.detect_weak_password_wrapper, args=(host,))
            threads.append(t)
            t.start()
        
        for t in threads:
            t.join()
        
        # 保存弱密码结果
        with open(self.args.weak_password_file, 'a') as f:
            for result in self.weak_password_results:
                f.write(f"{result['host']},{result['username']},{result['password']},{result['token']}\n")
        
        logger.info(f'弱密码扫描完成，发现 {len(self.weak_password_results)} 个弱密码')
    
    def detect_sensitive_info_wrapper(self, weak_password_result):
        """检测敏感信息的线程包装函数"""
        from config import SCAN_CONFIG
        
        host = weak_password_result['host']
        token = weak_password_result['token']
        logger.info(f'检测主机: {host}')
        
        try:
            # 获取配置列表
            config_list = get_config_list(host, token)
            if not config_list:
                logger.warning(f'未获取到配置列表: {host}')
                return
            
            logger.info(f'获取到 {len(config_list)} 个配置项')
            
            # 检测每个配置项
            for config_item in config_list:
                dataID = config_item.get('dataId')
                groupName = config_item.get('groupName')
                namespaceId = config_item.get('namespaceId')
                tenant = 'public'
                
                try:
                    # 获取配置内容
                    config_info = get_config(host, token, dataID, groupName, tenant, namespaceId)
                    if not config_info:
                        logger.warning(f'无法获取配置内容: {dataID} (组: {groupName})')
                        continue
                    
                    logger.info(f'检测配置文件: {dataID} (组: {groupName})')
                    
                    # 检测敏感信息
                    try:
                        if self.args.detect_method == 'ai':
                            sensitive_data = SensitiveInfoDetector.detect_with_ai(config_info)
                        else:
                            sensitive_data = SensitiveInfoDetector.detect_with_regex(config_info)
                        
                        # 检查是否有敏感信息
                        has_sensitive_info = False
                        for service_info in sensitive_data.get('services', []):
                            if any(service_info.get(key) for key in ['username', 'password', 'api_key', 'token', 'db_url', 'email', 'phone']):
                                has_sensitive_info = True
                                break
                        
                        # 保存结果
                        result_item = {
                            "host": host,
                            "dataId": dataID,
                            "groupName": groupName,
                            "namespaceId": namespaceId,
                            "config_content": config_info,
                            "sensitive_info": sensitive_data
                        }
                        
                        # 只添加有服务信息的结果
                        if sensitive_data.get('services'):
                            with self.lock:
                                self.sensitive_results.append(result_item)
                            if has_sensitive_info:
                                logger.info(f'发现敏感信息: {dataID}')
                                logger.debug(f'敏感信息详情: {json.dumps(sensitive_data, ensure_ascii=False, indent=2)}')
                            else:
                                logger.debug(f'未发现敏感信息: {dataID}')
                        else:
                            logger.debug(f'未识别到服务信息: {dataID}')
                    except Exception as e:
                        logger.error(f'检测敏感信息时出错: {dataID} - {str(e)}')
                        continue
                except Exception as e:
                    logger.error(f'处理配置项时出错: {dataID} - {str(e)}')
                    continue
        except Exception as e:
            logger.error(f'获取配置列表时出错: {host} - {str(e)}')
        
        # 添加延迟，避免API请求过快
        time.sleep(SCAN_CONFIG['delay'])
    
    def scan_sensitive_info(self):
        """扫描敏感信息"""
        logger.info('开始检测敏感信息...')
        
        if not self.weak_password_results:
            logger.info('没有发现弱密码，跳过敏感信息检测')
            return
        
        threads = []
        
        for result in self.weak_password_results:
            while threading.active_count() > self.args.threads:
                time.sleep(0.1)
            
            t = threading.Thread(target=self.detect_sensitive_info_wrapper, args=(result,))
            threads.append(t)
            t.start()
        
        for t in threads:
            t.join()
        
        # 保存敏感信息结果
        if self.sensitive_results:
            write_json(self.args.output, self.sensitive_results)
            logger.info(f'敏感信息检测完成，发现 {len(self.sensitive_results)} 个配置项')
        else:
            logger.info('未发现敏感信息')
    
    def run(self):
        """执行扫描"""
        # 读取CSV文件
        logger.info(f'读取资产数据文件: {self.args.file}')
        data = read_csv(self.args.file)
        hosts = data['host'].tolist()
        logger.info(f'共 {len(hosts)} 个主机')
        
        # 扫描弱密码
        self.scan_weak_passwords(hosts)
        
        # 扫描敏感信息
        self.scan_sensitive_info()
        
        logger.info('扫描完成！')


if __name__ == '__main__':
    args = parse_arguments()
    scanner = NacosScanner(args)
    scanner.run()
