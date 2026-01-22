#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
连接测试入口程序
用于测试MySQL和Redis连接
"""

import argparse
import json
from common.connection_tester import ConnectionTester
from common.file_utils import write_json
from common.logger import get_logger

# 获取日志记录器
logger = get_logger('test_connections')


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='Nacos配置连接测试工具')
    parser.add_argument('-f', '--file', required=True, help='敏感信息JSON文件路径')
    parser.add_argument('-o', '--output', default='successful_connections.json', help='成功连接输出文件路径')
    parser.add_argument('-t', '--threads', type=int, default=1024, help='并发线程数')
    return parser.parse_args()


def main():
    """主函数"""
    args = parse_arguments()
    
    # 创建连接测试器
    tester = ConnectionTester(max_workers=args.threads)
    
    # 运行连接测试
    success = tester.run(args.file)
    
    if success:
        # 获取成功的连接
        success_connections = tester.get_successful_connections()
        
        if success_connections:
            logger.info(f"将成功连接的数据库信息写入文件...")
            # 写入到JSON文件
            write_json(args.output, success_connections)
            logger.info(f"成功写入 {len(success_connections)} 个连接到 {args.output}")
        else:
            logger.info("没有成功的连接可以写入")
    
    logger.info("=" * 80)
    logger.info("测试完成")
    logger.info("=" * 80)


if __name__ == '__main__':
    logger.info("使用直接连接模式进行测试...")
    main()
