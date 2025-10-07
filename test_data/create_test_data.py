"""
创建测试数据脚本
运行此脚本生成测试Excel文件
"""
import pandas as pd

# 创建测试数据
data = [
    # 对话1
    {'dataset_id': 'customer_service_v1', 'dataset_name': '客服对话v1', 'conversation_id': 'conv_001', 'turn_index': 1, 'role': 'user', 'content_ja': 'こんにちは、注文を確認したいです', 'content_en': '', 'model_name': '', 'first_token_latency_ms': None, 'total_latency_ms': None, 'token_count': None, 'timestamp': '2025-01-15 10:00:00'},
    {'dataset_id': 'customer_service_v1', 'dataset_name': '客服対話v1', 'conversation_id': 'conv_001', 'turn_index': 2, 'role': 'assistant', 'content_ja': 'はい、注文番号を教えてください', 'content_en': '', 'model_name': 'gpt-4-1106', 'first_token_latency_ms': 245, 'total_latency_ms': 1823, 'token_count': 156, 'timestamp': '2025-01-15 10:00:05'},
    {'dataset_id': 'customer_service_v1', 'dataset_name': '客服対話v1', 'conversation_id': 'conv_001', 'turn_index': 3, 'role': 'user', 'content_ja': 'AB12345です', 'content_en': '', 'model_name': '', 'first_token_latency_ms': None, 'total_latency_ms': None, 'token_count': None, 'timestamp': '2025-01-15 10:00:10'},
    {'dataset_id': 'customer_service_v1', 'dataset_name': '客服対話v1', 'conversation_id': 'conv_001', 'turn_index': 4, 'role': 'assistant', 'content_ja': '確認しました。お客様の注文は発送済みです', 'content_en': '', 'model_name': 'gpt-4-1106', 'first_token_latency_ms': 189, 'total_latency_ms': 1456, 'token_count': 128, 'timestamp': '2025-01-15 10:00:15'},

    # 对话2
    {'dataset_id': 'customer_service_v1', 'dataset_name': '客服対話v1', 'conversation_id': 'conv_002', 'turn_index': 1, 'role': 'user', 'content_ja': '商品の返品をしたいです', 'content_en': '', 'model_name': '', 'first_token_latency_ms': None, 'total_latency_ms': None, 'token_count': None, 'timestamp': '2025-01-15 11:00:00'},
    {'dataset_id': 'customer_service_v1', 'dataset_name': '客服対話v1', 'conversation_id': 'conv_002', 'turn_index': 2, 'role': 'assistant', 'content_ja': '返品理由を教えていただけますか', 'content_en': '', 'model_name': 'gpt-4-1106', 'first_token_latency_ms': 312, 'total_latency_ms': 2134, 'token_count': 187, 'timestamp': '2025-01-15 11:00:05'},

    # 对话3 - 中文
    {'dataset_id': 'customer_service_v1', 'dataset_name': '客服対話v1', 'conversation_id': 'conv_003', 'turn_index': 1, 'role': 'user', 'content_ja': '你好，我想查询订单状态', 'content_en': '', 'model_name': '', 'first_token_latency_ms': None, 'total_latency_ms': None, 'token_count': None, 'timestamp': '2025-01-15 12:00:00'},
    {'dataset_id': 'customer_service_v1', 'dataset_name': '客服対話v1', 'conversation_id': 'conv_003', 'turn_index': 2, 'role': 'assistant', 'content_ja': '请提供您的订单号', 'content_en': '', 'model_name': 'gpt-4-1106', 'first_token_latency_ms': 201, 'total_latency_ms': 1567, 'token_count': 142, 'timestamp': '2025-01-15 12:00:05'},
]

df = pd.DataFrame(data)
df.to_excel('test_data/sample_conversations.xlsx', index=False)
print('✅ 测试数据创建成功: test_data/sample_conversations.xlsx')
print(f'共 {len(df)} 行数据，{df["conversation_id"].nunique()} 个对话')
