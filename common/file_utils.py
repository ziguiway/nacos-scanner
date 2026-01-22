import json
import pandas as pd

def read_csv(file_path):
    """读取CSV文件"""
    with open(file_path, mode='r', encoding='utf-8') as file:
        data = pd.read_csv(file)
    return data

def write_json(file_path, data, mode='w'):
    """写入JSON文件"""
    with open(file_path, mode=mode, encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def read_json(file_path):
    """读取JSON文件"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        # 尝试按JSON Lines格式读取
        data = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        data.append(json.loads(line))
            return data
        except Exception:
            return []

def append_file(file_path, content):
    """追加写入文件"""
    with open(file_path, 'a', encoding='utf-8') as f:
        f.write(content)
