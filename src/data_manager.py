"""
数据管理器模块
负责Excel数据的导入导出
"""
import logging
import pandas as pd
from pathlib import Path
from typing import Dict, Any, List, Tuple
from datetime import datetime
from src.database_function import (
    create_dataset, insert_conversation_turn,
    get_all_datasets, get_conversations_by_dataset,
    get_conversation_turns, get_manual_evaluation,
    get_ai_evaluation
)

logger = logging.getLogger(__name__)


class DataManager:
    """数据管理器"""

    def __init__(self):
        """初始化数据管理器"""
        self.required_columns = [
            'dataset_id', 'conversation_id', 'turn_index', 'role', 'content_ja'
        ]
        self.optional_columns = [
            'dataset_name', 'content_en', 'model_name',
            'first_token_latency_ms', 'total_latency_ms', 'token_count', 'timestamp'
        ]

    def get_excel_sheets(self, file_path: str) -> List[str]:
        """
        获取Excel文件中的所有sheet名称

        Args:
            file_path: Excel文件路径

        Returns:
            sheet名称列表
        """
        try:
            excel_file = pd.ExcelFile(file_path)
            return excel_file.sheet_names
        except Exception as e:
            logger.error(f"读取Excel sheet列表失败: {e}")
            return []

    def get_excel_columns(self, file_path: str, sheet_name: str = None) -> List[str]:
        """
        获取Excel文件中的列名

        Args:
            file_path: Excel文件路径
            sheet_name: sheet名称，None表示第一个sheet

        Returns:
            列名列表
        """
        try:
            df = pd.read_excel(file_path, sheet_name=sheet_name, nrows=0)
            return df.columns.tolist()
        except Exception as e:
            logger.error(f"读取Excel列名失败: {e}")
            return []

    def import_from_excel(
        self,
        file_path: str,
        sheet_name: str = None,
        field_mapping: Dict[str, str] = None
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        从Excel导入数据（支持sheet选择和字段映射）

        Args:
            file_path: Excel文件路径
            sheet_name: sheet名称，None表示第一个sheet
            field_mapping: 字段映射，key为系统字段名，value为Excel列名
                          例如: {'conversation_id': 'conv_id', 'content_ja': '原文'}

        Returns:
            (成功标志, 消息, 统计信息)
        """
        logger.info(f"开始导入Excel: {file_path}, sheet={sheet_name}")

        try:
            # 读取Excel
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            logger.info(f"读取Excel成功，共 {len(df)} 行")

            # 应用字段映射
            if field_mapping:
                # 反向映射：Excel列名 -> 系统字段名
                reverse_mapping = {v: k for k, v in field_mapping.items()}
                df = df.rename(columns=reverse_mapping)
                logger.info(f"应用字段映射: {reverse_mapping}")

            # 验证必需列
            missing_cols = [col for col in self.required_columns if col not in df.columns]
            if missing_cols:
                msg = f"缺少必需列: {', '.join(missing_cols)}"
                logger.error(msg)
                return False, msg, {}

            # 统计信息
            stats = {
                'total_rows': len(df),
                'datasets': df['dataset_id'].nunique(),
                'conversations': df['conversation_id'].nunique(),
                'success_count': 0,
                'error_count': 0
            }

            # 创建数据集
            datasets = df[['dataset_id', 'dataset_name']].drop_duplicates()
            for _, row in datasets.iterrows():
                dataset_id = row['dataset_id']
                dataset_name = row.get('dataset_name', dataset_id)
                create_dataset(dataset_id, dataset_name)

            # 导入对话数据
            for idx, row in df.iterrows():
                try:
                    result = insert_conversation_turn(
                        conversation_id=str(row['conversation_id']),
                        dataset_id=str(row['dataset_id']),
                        turn_index=int(row['turn_index']),
                        role=str(row['role']),
                        content_ja=str(row['content_ja']),
                        content_en=str(row['content_en']) if pd.notna(row.get('content_en')) else None,
                        model_name=str(row['model_name']) if pd.notna(row.get('model_name')) else None,
                        first_token_latency_ms=int(row['first_token_latency_ms']) if pd.notna(row.get('first_token_latency_ms')) else None,
                        total_latency_ms=int(row['total_latency_ms']) if pd.notna(row.get('total_latency_ms')) else None,
                        token_count=int(row['token_count']) if pd.notna(row.get('token_count')) else None,
                        timestamp=str(row['timestamp']) if pd.notna(row.get('timestamp')) else None
                    )
                    if result:
                        stats['success_count'] += 1
                    else:
                        stats['error_count'] += 1
                except Exception as e:
                    logger.error(f"导入第 {idx+1} 行失败: {e}")
                    stats['error_count'] += 1

            msg = f"导入完成: 成功 {stats['success_count']}/{stats['total_rows']}"
            logger.info(msg)
            return True, msg, stats

        except Exception as e:
            msg = f"导入失败: {e}"
            logger.error(msg)
            return False, msg, {}

    def export_to_excel(
        self,
        output_path: str,
        dataset_id: str = None,
        include_evaluations: bool = True
    ) -> Tuple[bool, str]:
        """
        导出数据到Excel

        Args:
            output_path: 输出文件路径
            dataset_id: 数据集ID，None表示导出全部
            include_evaluations: 是否包含评估数据

        Returns:
            (成功标志, 消息)
        """
        logger.info(f"开始导出Excel: {output_path}")

        try:
            # 获取数据集列表
            if dataset_id:
                dataset_ids = [dataset_id]
            else:
                datasets = get_all_datasets()
                dataset_ids = [ds['dataset_id'] for ds in datasets]

            # 收集所有数据
            all_data = []

            for ds_id in dataset_ids:
                conversation_ids = get_conversations_by_dataset(ds_id)

                for conv_id in conversation_ids:
                    turns = get_conversation_turns(conv_id)

                    # 获取评估数据
                    manual_eval = None
                    ai_eval = None
                    if include_evaluations:
                        manual_eval = get_manual_evaluation(conv_id)
                        ai_eval = get_ai_evaluation(conv_id)

                    for turn in turns:
                        row = {
                            'dataset_id': turn['dataset_id'],
                            'conversation_id': turn['conversation_id'],
                            'turn_index': turn['turn_index'],
                            'role': turn['role'],
                            'content_ja': turn['content_ja'],
                            'content_en': turn['content_en'],
                            'model_name': turn['model_name'],
                            'first_token_latency_ms': turn['first_token_latency_ms'],
                            'total_latency_ms': turn['total_latency_ms'],
                            'token_count': turn['token_count'],
                            'timestamp': turn['timestamp']
                        }

                        # 添加评估数据（只在第一轮添加）
                        if include_evaluations and turn['turn_index'] == 1:
                            if manual_eval:
                                row.update({
                                    'quality_score': manual_eval.get('quality_score'),
                                    'is_correct': manual_eval.get('is_correct'),
                                    'issue_category': manual_eval.get('issue_category'),
                                    'notes': manual_eval.get('notes')
                                })
                            if ai_eval:
                                row.update({
                                    'ai_overall_score': ai_eval.get('overall_score'),
                                    'ai_summary': ai_eval.get('summary')
                                })

                        all_data.append(row)

            # 创建DataFrame
            df = pd.DataFrame(all_data)

            # 导出Excel
            df.to_excel(output_path, index=False)

            msg = f"导出成功: {len(all_data)} 行数据"
            logger.info(msg)
            return True, msg

        except Exception as e:
            msg = f"导出失败: {e}"
            logger.error(msg)
            return False, msg


# 全局数据管理器实例
data_manager = DataManager()
