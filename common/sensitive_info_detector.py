import json
import re
import requests

class SensitiveInfoDetector:
    """敏感信息检测器，支持AI和正则表达式两种检测方式"""
    
    # 正则表达式模式（增强版）
    SENSITIVE_PATTERNS = {
        'username': [
            r'\s*username\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*user\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*dbuser\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*account\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*login\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*name\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*user[_-]name\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*userid\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*uid\s*[:=]\s*["\']?([^"\'\s;]+)["\']?'
        ],
        'password': [
            r'\s*password\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*pwd\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*pass\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*secret\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*passwd\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*secret[_-]key\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*pwd\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*password[_-]encrypted\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*pass[_-]phrase\s*[:=]\s*["\']?([^"\'\s;]+)["\']?'
        ],
        'api_key': [
            r'\s*api[._-]?key\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*access[._-]?key\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*app[._-]?key\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*appid\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*app[._-]?secret\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*api[._-]?secret\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*api[._-]?token\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*app[._-]?id\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*api[._-]secret\s*[:=]\s*["\']?([^"\'\s;]+)["\']?'
        ],
        'token': [
            r'\s*token\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*access[._-]?token\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*jwt[._-]?secret\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*bearer\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*auth[._-]?token\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*token[._-]?secret\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*refresh[._-]?token\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*auth[._-]?key\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*jwt[._-]?key\s*[:=]\s*["\']?([^"\'\s;]+)["\']?'
        ],
        'secret_key': [
            r'\s*secret[._-]?key\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*private[._-]?key\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*public[._-]?key\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*key[._-]?pair\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*jwt[._-]?secret\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*jwt[._-]?key\s*[:=]\s*["\']?([^"\'\s;]+)["\']?'
        ],
        'access_key': [
            r'\s*access[._-]?key[._-]?id\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*secret[._-]?access[._-]?key\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*access[._-]?key\s*[:=]\s*["\']?([^"\'\s;]+)["\']?'
        ],
        'db_url': [
            r'\s*url\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*connection\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'\s*dsn\s*[:=]\s*["\']?([^"\'\s;]+)["\']?',
            r'jdbc:\w+://[^"\'\s;]+',
            r'mongodb://[^"\'\s;]+',
            r'redis://[^"\'\s;]+'
        ],
        'email': [
            r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        ],
        'phone': [
            r'1[3-9]\d{9}',
            r'\+?861[3-9]\d{9}',
            r'\+?86\s*1[3-9]\s*\d{4}\s*\d{4}'
        ],
        'connection_string': [
            r'\s*connection[_-]string\s*[:=]\s*["\']?([^"\';]+)["\']?',
            r'\s*conn[_-]string\s*[:=]\s*["\']?([^"\';]+)["\']?'
        ]
    }
    
    @staticmethod
    def is_commented(line):
        """判断是否为注释行"""
        stripped_line = line.strip()
        return stripped_line.startswith('#') or stripped_line.startswith('//') or stripped_line.startswith('/*')
    
    @classmethod
    def detect_with_regex(cls, config_content):
        """使用正则表达式检测敏感信息"""
        # 按行处理，排除注释行
        lines = config_content.split('\n')
        non_commented_lines = []
        for line in lines:
            if not cls.is_commented(line):
                non_commented_lines.append(line)
        
        # 合并非注释行
        non_commented_content = '\n'.join(non_commented_lines)
        
        # 检测服务名称
        detected_services = set()
        
        # 1. 检测具体的微服务名称
        app_name_match = re.search(r'\s*spring\.application\.name\s*[:=]\s*["\']?([^"\'\s;]+)["\']?', non_commented_content)
        if app_name_match:
            app_name = app_name_match.group(1)
            detected_services.add(app_name)
        
        # 2. 检测数据库服务
        if re.search(r'\s*jdbc:mysql://', non_commented_content, re.IGNORECASE):
            detected_services.add('mysql')
        if re.search(r'\s*jdbc:postgresql://', non_commented_content, re.IGNORECASE):
            detected_services.add('postgres')
        if re.search(r'\s*spring\.data\.redis', non_commented_content, re.IGNORECASE):
            detected_services.add('redis')
        if re.search(r'\s*mongodb', non_commented_content, re.IGNORECASE):
            detected_services.add('mongodb')
        
        # 3. 检测云服务
        if re.search(r'\s*aliyun', non_commented_content, re.IGNORECASE):
            detected_services.add('aliyun')
        if re.search(r'\s*tencent', non_commented_content, re.IGNORECASE):
            detected_services.add('tencent')
        if re.search(r'\s*netease', non_commented_content, re.IGNORECASE):
            detected_services.add('netease')
        if re.search(r'\s*aws', non_commented_content, re.IGNORECASE):
            detected_services.add('aws')
        if re.search(r'\s*azure', non_commented_content, re.IGNORECASE):
            detected_services.add('azure')
        if re.search(r'\s*google', non_commented_content, re.IGNORECASE):
            detected_services.add('google')
        
        # 4. 检测组件服务
        if re.search(r'\s*druid', non_commented_content, re.IGNORECASE):
            detected_services.add('druid')
        if re.search(r'\s*kafka', non_commented_content, re.IGNORECASE):
            detected_services.add('kafka')
        if re.search(r'\s*rabbitmq', non_commented_content, re.IGNORECASE):
            detected_services.add('rabbitmq')
        if re.search(r'\s*elasticsearch', non_commented_content, re.IGNORECASE):
            detected_services.add('elasticsearch')
        if re.search(r'\s*minio', non_commented_content, re.IGNORECASE):
            detected_services.add('minio')
        if re.search(r'\s*openai', non_commented_content, re.IGNORECASE):
            detected_services.add('openai')
        
        # 5. 检测路由ID
        route_matches = re.findall(r'\s*id\s*[:=]\s*["\']?([^"\'\s;]+)["\']?', non_commented_content)
        for route_id in route_matches:
            if route_id and not route_id.startswith('#'):
                detected_services.add(route_id)
        
        # 如果没有检测到服务名称，使用默认服务名称
        if not detected_services:
            detected_services.add('default')
        
        # 为每个服务提取敏感信息
        services = []
        for service_name in detected_services:
            service_info = {
                'service': service_name,
                'username': '',
                'password': '',
                'api_key': '',
                'token': '',
                'db_url': '',
                'email': '',
                'phone': '',
                'secret_key': '',
                'access_key': '',
                'connection_string': ''
            }
            
            # 提取敏感信息
            for info_type, patterns in cls.SENSITIVE_PATTERNS.items():
                for pattern in patterns:
                    matches = re.findall(pattern, non_commented_content, re.IGNORECASE)
                    if matches:
                        # 过滤掉空匹配
                        valid_matches = [match for match in matches if match]
                        if valid_matches:
                            # 使用第一个有效匹配结果（更可靠）
                            matched_value = valid_matches[0]
                            # 清理匹配结果
                            matched_value = matched_value.strip().strip('"').strip("'")
                            # 避免将配置键名作为值
                            if not matched_value.endswith(':') and len(matched_value) > 0:
                                service_info[info_type] = matched_value
                            break
            
            # 只添加有实际敏感信息的服务或重要服务
            has_sensitive = any(service_info.get(key) for key in ['username', 'password', 'api_key', 'token', 'db_url', 'email', 'phone', 'secret_key', 'access_key', 'connection_string'])
            if has_sensitive or service_name in ['mysql', 'redis', 'postgres', 'druid', 'aliyun', 'tencent', 'netease', 'openai', 'aws', 'azure', 'google']:
                services.append(service_info)
        
        return {
            'services': services
        }
    
    @classmethod
    def detect_with_ai(cls, config_content, api_key=None):
        """使用本地Ollama API检测敏感信息"""
        from config import AI_CONFIG
        
        try:
            url = AI_CONFIG['url']
            # 构建提示词
            prompt = cls._build_ai_prompt(config_content)
            
            payload = {
                "model": AI_CONFIG['model'],
                "prompt": prompt,
                "max_tokens": AI_CONFIG['max_tokens'],
                "temperature": AI_CONFIG['temperature'],
                "stream": AI_CONFIG['stream']
            }
            
            response = requests.post(url, json=payload, timeout=60)
            if response.status_code == 200:
                data = response.json()
                if 'response' in data:
                    result = data['response'].strip()
                    # 清理输出，确保只返回JSON
                    if '{' in result:
                        json_start = result.find('{')
                        json_end = result.rfind('}') + 1
                        if json_start != -1 and json_end != 0:
                            result = result[json_start:json_end]
                    return json.loads(result)
            return {'services': []}
        except Exception as e:
            return {'services': []}
    
    @staticmethod
    def _build_ai_prompt(config_content):
        """构建AI检测提示词"""
        prompt = f"# 角色定义\n"
        prompt += f"你是一个专业的敏感信息检测专家，专注于配置文件中的安全风险识别。你的任务是精确分析配置内容，提取服务名称和敏感信息，并严格按照指定格式输出结果。\n\n"
        
        prompt += f"# 核心指令\n"
        prompt += f"请严格按照以下步骤执行任务：\n"
        prompt += f"1. 分析配置内容，识别所有服务名称\n"
        prompt += f"2. 为每个服务提取对应的敏感信息\n"
        prompt += f"3. 排除明确指定的非敏感配置项\n"
        prompt += f"4. 以指定的JSON格式输出结果，确保格式完全正确\n\n"
        
        prompt += f"# 服务名称识别规则\n"
        prompt += f"从以下来源提取服务名称：\n"
        prompt += f"- spring.application.name、service.name等显式服务名称\n"
        prompt += f"- 数据库类型（如mysql、redis、mongodb等）\n"
        prompt += f"- 路由id（如gateway routes中的id字段）\n"
        prompt += f"- 云服务名称（如aliyun.sms、tencent.cos等）\n"
        prompt += f"- 微服务标识（如user-service、order-service等）\n"
        prompt += f"- 组件名称（如kafka、rabbitmq、elasticsearch等）\n\n"
        
        prompt += f"# 敏感信息识别规则\n"
        prompt += f"识别以下类型的敏感信息：\n"
        prompt += f"1. 账号：包含关键字username、user、dbuser、account、login等的配置值\n"
        prompt += f"2. 密码：包含关键字password、pwd、pass、secret、passwd、pwd等的配置值\n"
        prompt += f"3. API密钥：包含关键字api_key、api-key、apikey、access-key、access_key、secret-key、secret_key、app-key、app_key、appid、app-id、appsecret、app-secret等的配置值\n"
        prompt += f"4. 令牌：包含关键字token、access_token、jwt、bearer、auth_token等的配置值\n"
        prompt += f"5. 数据库连接信息：包含关键字url、connection、dsn等的配置值，特别是jdbc连接字符串\n"
        prompt += f"6. 邮箱地址：符合email格式（包含@符号）的配置值\n"
        prompt += f"7. 手机号：中国手机号（11位数字）的配置值\n\n"
        
        prompt += f"# 输出格式要求（必须严格遵守）\n"
        prompt += f"- 无论是否发现敏感信息，都必须返回一个包含services数组的JSON对象\n"
        prompt += f"- 只返回JSON格式，不包含任何其他文本\n"
        prompt += f"- 确保JSON格式完全正确，可直接被程序解析\n"
        prompt += f"- 对于不存在的敏感信息，使用空字符串''表示\n"
        prompt += f"\n"
        prompt += f"强制输出格式：\n"
        prompt += f"{{\n"
        prompt += f"  \"services\": [\n"
        prompt += f"    {{\n"
        prompt += f"      \"service\": \"服务名称\",\n"
        prompt += f"      \"username\": \"账号信息\",\n"
        prompt += f"      \"password\": \"密码信息\",\n"
        prompt += f"      \"api_key\": \"API密钥\",\n"
        prompt += f"      \"token\": \"令牌信息\",\n"
        prompt += f"      \"db_url\": \"数据库连接信息\",\n"
        prompt += f"      \"email\": \"邮箱地址\",\n"
        prompt += f"      \"phone\": \"手机号\"\n"
        prompt += f"    }}\n"
        prompt += f"  ]\n"
        prompt += f"}}\n\n"
        
        prompt += f"# 配置内容\n"
        prompt += f"{config_content}"
        
        return prompt
