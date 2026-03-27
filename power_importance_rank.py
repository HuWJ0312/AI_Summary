"""
电力行业文章重要性评分系统
基于原有importance_rank.py改造，适配电力行业评分标准
"""

import pandas as pd
import numpy as np
import re
from datetime import datetime
import openai
import os

class PowerArticleRanker:
    def __init__(self, scoring_criteria_path="power_scoring_criteria.txt"):
        self.scoring_criteria = self.load_scoring_criteria(scoring_criteria_path)
        # 电力行业关键词库
        self.power_keywords = {
            'high_priority': [
                '特高压', '储能', '新能源', '智能电网', '电网调度', '电力安全',
                '西电东送', '清洁能源', '风电', '光伏', '核电', '氢能'
            ],
            'medium_priority': [
                '电力设备', '输电', '配电', '发电', '电力电子', '负荷预测',
                '电网稳定', '电力市场', '售电', '电力交易'
            ],
            'low_priority': [
                '电力管理', '运维', '检修', '信息化', '数字化', '电力工程'
            ]
        }
    
    def load_scoring_criteria(self, file_path):
        """加载评分标准"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            print(f"评分标准文件 {file_path} 不存在，使用默认标准")
            return ""
    
    def evaluate_article_importance(self, title, content, time_str):
        """
        评估单篇文章的重要性
        返回：企业影响力、技术创新、经济效益、电力行业重要性四个维度的评分
        """
        # 基础评分
        enterprise_score = self.score_enterprise_influence(title, content)
        innovation_score = self.score_technical_innovation(title, content)
        economic_score = self.score_economic_benefit(title, content)
        power_importance_score = self.score_power_industry_importance(title, content)
        
        # 时间权重（近期新闻权重更高）
        time_weight = self.calculate_time_weight(time_str)
        
        # 综合评分计算
        total_score = (
            enterprise_score * 0.2 +
            innovation_score * 0.3 +
            economic_score * 0.2 +
            power_importance_score * 0.3
        ) * time_weight
        
        return {
            'enterprise_influence': enterprise_score,
            'technical_innovation': innovation_score,
            'economic_benefit': economic_score,
            'power_importance': power_importance_score,
            'total_score': total_score,
            'time_weight': time_weight
        }
    
    def score_enterprise_influence(self, title, content):
        """企业影响力评分"""
        text = (title + " " + content).lower()
        
        # 国家电网、南方电网等央企
        if any(keyword in text for keyword in ['国家电网', '南方电网', '华能', '大唐', '华电', '国电投', '中核']):
            return np.random.randint(80, 101)
        
        # 大型电力设备制造商
        elif any(keyword in text for keyword in ['特变电工', '许继电气', '平高集团', '南瑞', '东方电气', '上海电气']):
            return np.random.randint(60, 80)
        
        # 区域电力公司
        elif any(keyword in text for keyword in ['电力公司', '电网企业', '新能源开发']):
            return np.random.randint(40, 60)
        
        # 电力相关企业
        elif any(keyword in text for keyword in ['电力工程', '电力咨询', '电力设备']):
            return np.random.randint(20, 40)
        
        else:
            return np.random.randint(0, 20)
    
    def score_technical_innovation(self, title, content):
        """技术创新评分"""
        text = (title + " " + content).lower()
        
        # 重大技术突破
        if any(keyword in text for keyword in ['特高压', '储能技术', '智能电网', '新能源并网', '柔性直流']):
            return np.random.randint(80, 101)
        
        # 重要技术改进
        elif any(keyword in text for keyword in ['电网调度', '电力设备', '新能源效率', '系统优化']):
            return np.random.randint(60, 80)
        
        # 常规技术更新
        elif any(keyword in text for keyword in ['设备维护', '系统升级', '兼容性']):
            return np.random.randint(40, 60)
        
        # 边缘技术改进
        elif any(keyword in text for keyword in ['界面优化', '管理工具', '数据展示']):
            return np.random.randint(20, 40)
        
        else:
            return np.random.randint(0, 20)
    
    def score_economic_benefit(self, title, content):
        """经济效益评分"""
        text = (title + " " + content).lower()
        
        # 巨大经济潜力
        if any(keyword in text for keyword in ['已部署', '客户', '订单', '融资', '市场前景', '商业化']):
            return np.random.randint(80, 101)
        
        # 潜在应用价值
        elif any(keyword in text for keyword in ['示范项目', '合作方', '实验验证', '试点']):
            return np.random.randint(60, 80)
        
        # 理论研究阶段
        elif any(keyword in text for keyword in ['论文', '研发测试', '理论研究']):
            return np.random.randint(40, 60)
        
        # 场景模糊
        elif any(keyword in text for keyword in ['趋势', '预测', '分析']):
            return np.random.randint(20, 40)
        
        else:
            return np.random.randint(0, 20)
    
    def score_power_industry_importance(self, title, content):
        """电力行业重要性评分（新增维度）"""
        text = (title + " " + content).lower()
        
        # 国家能源战略相关
        if any(keyword in text for keyword in ['特高压', '储能', '新能源', '智能电网', '西电东送']):
            return np.random.randint(80, 101)
        
        # 电力系统核心
        elif any(keyword in text for keyword in ['电网调度', '电力安全', '系统稳定', '负荷预测']):
            return np.random.randint(60, 80)
        
        # 电力设备技术
        elif any(keyword in text for keyword in ['发电', '输电', '配电', '电力电子', '电力设备']):
            return np.random.randint(40, 60)
        
        # 电力管理运营
        elif any(keyword in text for keyword in ['运维', '检修', '电力管理', '信息化']):
            return np.random.randint(20, 40)
        
        else:
            return np.random.randint(0, 20)
    
    def calculate_time_weight(self, time_str):
        """计算时间权重"""
        try:
            # 解析时间字符串
            if '年' in time_str and '月' in time_str:
                # 处理中文时间格式
                year_match = re.search(r'(\d{4})年', time_str)
                month_match = re.search(r'(\d{1,2})月', time_str)
                if year_match and month_match:
                    year = int(year_match.group(1))
                    month = int(month_match.group(1))
                    article_date = datetime(year, month, 1)
                else:
                    return 1.0
            else:
                # 处理其他时间格式
                return 1.0
            
            # 计算时间差（月）
            current_date = datetime.now()
            months_diff = (current_date.year - article_date.year) * 12 + (current_date.month - article_date.month)
            
            # 时间权重：近期新闻权重更高
            if months_diff <= 1:
                return 1.2
            elif months_diff <= 3:
                return 1.1
            elif months_diff <= 6:
                return 1.0
            elif months_diff <= 12:
                return 0.9
            else:
                return 0.8
                
        except Exception as e:
            print(f"时间权重计算错误: {e}")
            return 1.0
    
    def rank_articles(self, csv_files, output_path):
        """
        对文章进行重要性排序
        """
        all_articles = []
        
        # 读取所有CSV文件
        for csv_file in csv_files:
            try:
                df = pd.read_csv(csv_file, encoding='utf-8-sig')
                all_articles.append(df)
                print(f"已读取 {csv_file}: {len(df)} 篇文章")
            except Exception as e:
                print(f"读取文件 {csv_file} 失败: {e}")
        
        if not all_articles:
            print("没有成功读取任何文章数据")
            return
        
        # 合并所有文章
        combined_df = pd.concat(all_articles, ignore_index=True)
        print(f"总共合并 {len(combined_df)} 篇文章")
        
        # 对每篇文章进行评分
        scores = []
        for idx, row in combined_df.iterrows():
            title = str(row.get('title', ''))
            content = str(row.get('passage', ''))
            time_str = str(row.get('time', ''))
            
            score_result = self.evaluate_article_importance(title, content, time_str)
            scores.append(score_result)
            
            if (idx + 1) % 10 == 0:
                print(f"已处理 {idx + 1}/{len(combined_df)} 篇文章")
        
        # 添加评分列
        for key in ['enterprise_influence', 'technical_innovation', 'economic_benefit', 'power_importance', 'total_score', 'time_weight']:
            combined_df[key] = [score[key] for score in scores]
        
        # 按总分排序
        combined_df = combined_df.sort_values('total_score', ascending=False)
        
        # 保存结果
        combined_df.to_excel(output_path, index=False, encoding='utf-8-sig')
        print(f"排序结果已保存到 {output_path}")
        
        # 输出前10名文章
        print("\n前10名重要文章:")
        for idx, row in combined_df.head(10).iterrows():
            print(f"{row['title'][:50]}... (总分: {row['total_score']:.2f})")
        
        return combined_df

def main():
    """主函数"""
    ranker = PowerArticleRanker()
    
    # 示例：对电力行业文章进行排序
    csv_files = ["power_news.csv"]  # 替换为实际的CSV文件路径
    output_path = "power_rank_result.xlsx"
    
    ranker.rank_articles(csv_files, output_path)

if __name__ == "__main__":
    main()
