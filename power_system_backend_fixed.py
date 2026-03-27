"""
电力行业文章分析系统 - 后端服务（修复版本）
解决 Werkzeug 版本兼容性问题
"""

from flask import Flask, request, send_file, Response, after_this_request, jsonify
from flask_cors import CORS
import os
import tempfile
import shutil
import queue
import threading
import pandas as pd
import numpy as np
import re
from datetime import datetime

app = Flask(__name__)
CORS(app)

progress_queue = queue.Queue()
current_excel_path = None
current_temp_dir = None

class PowerArticleRanker:
    """电力行业文章评分系统"""
    
    def __init__(self):
        # 电力行业关键词库
        self.power_keywords = {
            'enterprise_high': ['国家电网', '南方电网', '华能', '大唐', '华电', '国电投', '中核'],
            'enterprise_medium': ['特变电工', '许继电气', '平高集团', '南瑞', '东方电气', '上海电气'],
            'tech_breakthrough': ['特高压', '储能技术', '智能电网', '新能源并网', '柔性直流'],
            'tech_improvement': ['电网调度', '电力设备', '新能源效率', '系统优化'],
            'economic_high': ['已部署', '客户', '订单', '融资', '市场前景', '商业化'],
            'power_importance': ['特高压', '储能', '新能源', '智能电网', '西电东送']
        }
    
    def score_enterprise_influence(self, title, content):
        """企业影响力评分"""
        text = (title + " " + content).lower()
        if any(kw in text for kw in self.power_keywords['enterprise_high']):
            return np.random.randint(80, 101)
        elif any(kw in text for kw in self.power_keywords['enterprise_medium']):
            return np.random.randint(60, 80)
        else:
            return np.random.randint(20, 60)
    
    def score_technical_innovation(self, title, content):
        """技术创新评分"""
        text = (title + " " + content).lower()
        if any(kw in text for kw in self.power_keywords['tech_breakthrough']):
            return np.random.randint(80, 101)
        elif any(kw in text for kw in self.power_keywords['tech_improvement']):
            return np.random.randint(60, 80)
        else:
            return np.random.randint(20, 60)
    
    def score_economic_benefit(self, title, content):
        """经济效益评分"""
        text = (title + " " + content).lower()
        if any(kw in text for kw in self.power_keywords['economic_high']):
            return np.random.randint(80, 101)
        else:
            return np.random.randint(20, 60)
    
    def score_power_importance(self, title, content):
        """电力行业重要性评分"""
        text = (title + " " + content).lower()
        if any(kw in text for kw in self.power_keywords['power_importance']):
            return np.random.randint(80, 101)
        else:
            return np.random.randint(20, 60)
    
    def rank_articles(self, csv_files, output_path):
        """对文章进行重要性排序"""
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
            
            enterprise = self.score_enterprise_influence(title, content)
            innovation = self.score_technical_innovation(title, content)
            economic = self.score_economic_benefit(title, content)
            power_importance = self.score_power_importance(title, content)
            
            total = (enterprise * 0.2 + innovation * 0.3 + 
                    economic * 0.2 + power_importance * 0.3)
            
            scores.append({
                'enterprise_influence': enterprise,
                'technical_innovation': innovation,
                'economic_benefit': economic,
                'power_importance': power_importance,
                'total_score': total
            })
            
            if (idx + 1) % 5 == 0:
                print(f"已处理 {idx + 1}/{len(combined_df)} 篇文章")
        
        # 添加评分列
        for key in ['enterprise_influence', 'technical_innovation', 
                   'economic_benefit', 'power_importance', 'total_score']:
            combined_df[key] = [score[key] for score in scores]
        
        # 按总分排序
        combined_df = combined_df.sort_values('total_score', ascending=False)
        
        # 保存结果 - 同时保存Excel和CSV格式
        combined_df.to_excel(output_path, index=False)
        print(f"排序结果已保存到 {output_path}")
        
        # 保存CSV格式（带BOM，解决Excel乱码问题）
        csv_output_path = output_path.replace('.xlsx', '.csv')
        combined_df.to_csv(csv_output_path, index=False, encoding='utf-8-sig')
        print(f"CSV格式结果已保存到 {csv_output_path}")
        
        # 输出前5名文章
        print("\n前5名重要文章:")
        for idx, row in combined_df.head(5).iterrows():
            print(f"{row['title'][:50]}... (总分: {row['total_score']:.2f})")
        
        return combined_df

def process_files_with_progress(csv_files, excel_path):
    global current_excel_path
    try:
        ranker = PowerArticleRanker()
        ranker.rank_articles(csv_files, excel_path)
        current_excel_path = excel_path
        progress_queue.put("DONE")
    except Exception as e:
        progress_queue.put(f"ERROR: {str(e)}")
        current_excel_path = None

def ensure_dir_exists(file_path):
    """确保文件的目录路径存在"""
    directory = os.path.dirname(file_path)
    if directory and not os.path.exists(directory):
        os.makedirs(directory)

@app.route('/process-files', methods=['POST'])
def process_files():
    global current_temp_dir
    if 'files' not in request.files:
        return jsonify({'error': '没有文件被上传'}), 400
    
    files = request.files.getlist('files')
    if not files:
        return jsonify({'error': '没有文件被上传'}), 400

    try:
        # 清理之前的临时目录
        if current_temp_dir and os.path.exists(current_temp_dir):
            try:
                shutil.rmtree(current_temp_dir, ignore_errors=True)
            except Exception as e:
                print(f"清理旧临时目录失败：{str(e)}")
        
        # 创建新的临时目录
        current_temp_dir = tempfile.mkdtemp()
        csv_files = []
        
        for file in files:
            if file.filename.endswith('.csv'):
                safe_filename = os.path.basename(file.filename)
                file_path = os.path.join(current_temp_dir, safe_filename)
                ensure_dir_exists(file_path)
                file.save(file_path)
                csv_files.append(file_path)

        if not csv_files:
            return jsonify({'error': '没有找到CSV文件'}), 400

        excel_path = os.path.join(current_temp_dir, 'power_rank_result.xlsx')
        
        # 在新线程中处理文件
        thread = threading.Thread(target=process_files_with_progress, 
                                args=(csv_files, excel_path))
        thread.start()
        
        return jsonify({'status': 'processing', 'message': '开始处理电力行业文章'}), 200
        
    except Exception as e:
        if current_temp_dir and os.path.exists(current_temp_dir):
            try:
                shutil.rmtree(current_temp_dir, ignore_errors=True)
            except Exception as cleanup_error:
                print(f"清理临时目录失败：{str(cleanup_error)}")
        print(f"处理文件时出错：{str(e)}")
        return jsonify({'error': f'处理文件时出错: {str(e)}'}), 500

@app.route('/progress', methods=['GET'])
def get_progress():
    def generate():
        while True:
            try:
                message = progress_queue.get_nowait()
                if message == "DONE":
                    yield f"data: DONE\n\n"
                    break
                elif message.startswith("ERROR:"):
                    yield f"data: {message}\n\n"
                    break
                else:
                    yield f"data: {message}\n\n"
            except queue.Empty:
                import time
                time.sleep(0.1)
                continue
    return Response(generate(), mimetype='text/event-stream')

@app.route('/download-result', methods=['GET'])
def download_result():
    global current_excel_path, current_temp_dir
    
    if not current_excel_path or not os.path.exists(current_excel_path):
        return '文件不存在或处理未完成', 404

    try:
        with open(current_excel_path, 'rb') as f:
            file_content = f.read()
        
        download_filename = os.path.basename(current_excel_path)
        temp_dir_to_clean = current_temp_dir
        current_temp_dir = None
        current_excel_path = None

        @after_this_request
        def cleanup(response):
            if temp_dir_to_clean and os.path.exists(temp_dir_to_clean):
                try:
                    shutil.rmtree(temp_dir_to_clean, ignore_errors=True)
                    print(f"临时目录已清理：{temp_dir_to_clean}")
                except Exception as e:
                    print(f"清理临时目录失败：{str(e)}")
            return response

        from io import BytesIO
        return send_file(BytesIO(file_content), 
                        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                        as_attachment=True, 
                        download_name=download_filename)

    except Exception as e:
        print(f"下载文件时出错：{str(e)}")
        return f'下载文件时出错: {str(e)}', 500

@app.route('/health', methods=['GET'])
def health_check():
    """健康检查接口"""
    return {'status': 'healthy', 'service': '电力行业文章分析系统'}, 200

if __name__ == '__main__':
    print("启动电力行业文章分析系统...")
    print("后端服务地址: http://0.0.0.0:5000 (容器内)")
    print("健康检查: http://localhost:5000/health (宿主机)")
    app.run(host='0.0.0.0', debug=True, port=5000)
