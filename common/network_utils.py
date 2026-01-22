import json
import requests
from config import SCAN_CONFIG
from common.exceptions import NetworkError, AuthenticationError

def detect_weak_password(host, username, password, timeout=None):
    """检测Nacos弱密码"""
    if timeout is None:
        timeout = SCAN_CONFIG['timeout']
    
    try:
        response = requests.post(
            f'http://{host}/v3/auth/user/login',
            data={
                'username': username,
                'password': password
            },
            timeout=timeout
        )
        
        if response.status_code == 200:
            response_json = response.json()
            if 'accessToken' in response_json:
                return {
                    'success': True,
                    'host': host,
                    'username': username,
                    'password': password,
                    'token': response_json['accessToken']
                }
            return {
                'success': False,
                'error': f"Login successful but no accessToken found for {username}@{host}"
            }
        elif response.status_code == 401:
            return {
                'success': False,
                'error': f"Invalid credentials for {username}@{host}"
            }
        else:
            return {
                'success': False,
                'error': f"Server returned unexpected status code {response.status_code} for {host}"
            }
    except requests.exceptions.ConnectionError as e:
        return {
            'success': False,
            'error': f"Connection refused by {host}: {str(e)}"
        }
    except requests.exceptions.Timeout as e:
        return {
            'success': False,
            'error': f"Request timed out for {host} after {timeout} seconds"
        }
    except requests.exceptions.RequestException as e:
        return {
            'success': False,
            'error': f"Request failed for {host}: {str(e)}"
        }
    except json.JSONDecodeError as e:
        return {
            'success': False,
            'error': f"Failed to parse response from {host}: {str(e)}"
        }
    except Exception as e:
        return {
            'success': False,
            'error': f"Unexpected error for {host}: {str(e)}"
        }

def get_config(host, token, dataID, groupName, tenant, namespaceId, timeout=None):
    """获取Nacos配置"""
    if timeout is None:
        timeout = SCAN_CONFIG['timeout']
    
    url = f"http://{host}/v3/console/cs/config?&dataId={dataID}&groupName={groupName}&tenant={tenant}&namespaceId={namespaceId}"
    headers = {
        'accept': 'application/json, text/plain, */*',
        'accept-encoding': 'gzip, deflate',
        'accept-language': 'zh-CN,zh;q=0.9',
        'accessToken': token,
        'Host': host,
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/',
        'Referer': f'http://{host}'
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=timeout)
        
        if response.status_code == 200:
            response_json = response.json()
            if 'data' in response_json and response_json['data']:
                return response_json['data'].get('content')
            return None
        elif response.status_code == 401:
            raise AuthenticationError(f"Invalid token for {host}", host=host)
        elif response.status_code == 404:
            return None
        else:
            response.raise_for_status()
    except requests.exceptions.ConnectionError as e:
        raise NetworkError(f"Connection refused by {host}", host=host) from e
    except requests.exceptions.Timeout as e:
        raise NetworkError(f"Request timed out for {host} after {timeout} seconds", host=host) from e
    except requests.exceptions.RequestException as e:
        raise NetworkError(f"Request failed for {host}", host=host) from e
    except json.JSONDecodeError as e:
        raise NetworkError(f"Failed to parse response from {host}", host=host) from e
    return None

def get_config_list(host, token, pageNo=1, pageSize=10, namespaceId='public', timeout=None):
    """获取Nacos配置列表"""
    if timeout is None:
        timeout = SCAN_CONFIG['timeout']
    
    url = f'http://{host}/v3/console/cs/config/list?dataId=&groupName=&appName=&configTags=&pageNo={pageNo}&pageSize={pageSize}&namespaceId={namespaceId}&type=&search=blur&username=nacos'
    headers = {
        'accept': 'application/json, text/plain, */*',
        'accept-encoding': 'gzip, deflate',
        'accept-language': 'zh-CN,zh;q=0.9',
        'accessToken': token,
        'Host': host,
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/',
        'Referer': f'http://{host}'
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=timeout)
        
        if response.status_code == 200:
            response_json = response.json()
            if 'data' in response_json and response_json['data']:
                return response_json['data'].get('pageItems', [])
            return []
        elif response.status_code == 401:
            raise AuthenticationError(f"Invalid token for {host}", host=host)
        else:
            response.raise_for_status()
    except requests.exceptions.ConnectionError as e:
        raise NetworkError(f"Connection refused by {host}", host=host) from e
    except requests.exceptions.Timeout as e:
        raise NetworkError(f"Request timed out for {host} after {timeout} seconds", host=host) from e
    except requests.exceptions.RequestException as e:
        raise NetworkError(f"Request failed for {host}", host=host) from e
    except json.JSONDecodeError as e:
        raise NetworkError(f"Failed to parse response from {host}", host=host) from e
    return []
