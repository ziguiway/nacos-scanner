#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JSON文件去重工具
用于去除成功连接JSON文件中的重复记录
"""

import argparse
import json
from common.logger import get_logger
from common.file_utils import read_json, write_json

# 获取日志记录器
logger = get_logger('dedup_json')


def remove_duplicate_connections(connections):
    """去除重复的连接
    
    Args:
        connections (list): 连接列表
        
    Returns:
        list: 去重后的连接列表
    """
    seen = set()
    unique_connections = []
    
    for conn in connections:
        # 定义连接的唯一标识符
        if conn['type'] == 'mysql':
            # MySQL连接：基于类型、主机、端口、数据库名、用户名和密码
            key = (conn['type'], conn['host'], conn['port'], conn['db'], conn['username'], conn['password'])
        elif conn['type'] == 'redis':
            # Redis连接：基于类型、主机、端口和密码
            key = (conn['type'], conn['host'], conn['port'], conn['password'])
        else:
            # 其他类型连接：基于所有字段
            key = tuple(sorted(conn.items()))
        
        if key not in seen:
            seen.add(key)
            unique_connections.append(conn)
    
    return unique_connections


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='JSON文件去重工具')
    parser.add_argument('-f', '--file', required=True, help='要去重的JSON文件路径')
    parser.add_argument('-o', '--output', help='去重后的输出文件路径，默认覆盖原文件')
    return parser.parse_args()


def main():
    """主函数"""
    args = parse_arguments()
    
    # 读取JSON文件
    logger.info(f"读取JSON文件: {args.file}")
    connections = read_json(args.file)
    
    if not connections:
        logger.info("JSON文件为空或无法读取")
        return
    
    logger.info(f"读取到 {len(connections)} 个连接记录")
    
    # 去重处理
    unique_connections = remove_duplicate_connections(connections)
    
    original_count = len(connections)
    unique_count = len(unique_connections)
    duplicate_count = original_count - unique_count
    
    logger.info(f"去重前：{original_count} 个连接")
    logger.info(f"去重后：{unique_count} 个连接")
    logger.info(f"去除了 {duplicate_count} 个重复连接")
    
    # 确定输出文件路径
    output_file = args.output if args.output else args.file
    
    # 写入文件
    logger.info(f"将去重后的连接写入文件: {output_file}")
    write_json(output_file, unique_connections)
    
    logger.info(f"成功写入 {unique_count} 个连接记录到 {output_file}")
    logger.info("去重完成！")


if __name__ == '__main__':
    main()
