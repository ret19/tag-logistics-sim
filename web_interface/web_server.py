#!/usr/bin/env python3
"""
物流仿真WEB服务器
为Godot提供REST API接口，运行物流仿真并返回结果
"""
import json
import sys
import os
import threading
import time
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError

from flask import Flask, jsonify, request
from flask_cors import CORS

from config import Config

# 设置日志记录器
logger = logging.getLogger(__name__)

# 将项目根目录加入 sys.path，以便直接导入仿真模块
_project_root = str(Config.PROJECT_ROOT)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

# 尝试直接导入仿真核心函数
try:
    from src.core.simulator import run_simulation as _direct_run_simulation
    _HAS_DIRECT_IMPORT = True
    logger.info("仿真核心模块加载成功（直接调用模式）")
except ImportError as e:
    _HAS_DIRECT_IMPORT = False
    logger.warning("无法直接导入仿真模块，回退到子进程模式: %s", e)

# 创建Flask应用
app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": ["http://localhost:*", "http://127.0.0.1:*"]}})

# 存储仿真结果
simulation_results: Dict[str, Dict[str, Any]] = {}
# 存储最新的结果ID
latest_results: List[str] = []

# 线程锁
results_lock = threading.Lock()
# 线程池（用于超时控制）
_executor = ThreadPoolExecutor(max_workers=4)


class SimulationManager:
    """仿真管理器"""

    @staticmethod
    def _call_simulation_direct(input_data: Dict[str, Any], sim_id: str) -> Dict[str, Any]:
        """直接调用仿真函数（进程内调用，无子进程开销）"""
        start_time = time.time()
        output_data = _direct_run_simulation(input_data)
        elapsed_time = time.time() - start_time

        output_data['meta']['execution_time'] = elapsed_time
        output_data['meta']['completion_time'] = datetime.now().isoformat()
        return output_data

    @staticmethod
    def _call_simulation_subprocess(input_data: Dict[str, Any], sim_id: str,
                                    timestamp: str) -> Dict[str, Any]:
        """通过子进程调用仿真（回退方案）"""
        import subprocess

        input_file = Config.get_temp_file_path(Config.INPUT_FILE_PATTERN, timestamp)
        output_file = Config.get_temp_file_path(Config.OUTPUT_FILE_PATTERN, timestamp)

        with open(input_file, 'w', encoding='utf-8') as f:
            json.dump(input_data, f, ensure_ascii=False, indent=2)

        sim_main_path = Config.PROJECT_ROOT / 'main.py'
        cmd = ['python', str(sim_main_path), '--input', str(input_file), '--output', str(output_file)]

        start_time = time.time()
        result = subprocess.run(cmd, capture_output=True, text=True,
                                timeout=Config.SIMULATION_TIMEOUT)
        elapsed_time = time.time() - start_time

        if result.returncode != 0:
            raise RuntimeError(result.stderr or "仿真子进程返回非零退出码")

        if not output_file.exists():
            raise FileNotFoundError(f"输出文件未生成: {output_file}")

        with open(output_file, 'r', encoding='utf-8') as f:
            output_data = json.load(f)

        output_data['meta']['execution_time'] = elapsed_time
        output_data['meta']['completion_time'] = datetime.now().isoformat()
        return output_data

    @staticmethod
    def run_simulation(input_data: Dict[str, Any]) -> Dict[str, Any]:
        """运行物流仿真。优先使用直接调用，失败时回退到子进程。"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        sim_id = input_data.get('meta', {}).get('sim_id', f'sim_{timestamp}')

        if 'meta' not in input_data:
            input_data['meta'] = {}
        input_data['meta']['sim_id'] = sim_id
        input_data['meta']['request_time'] = datetime.now().isoformat()

        # 调试模式下保存输入文件
        if Config.SAVE_TEMP_FILES:
            input_file = Config.get_temp_file_path(Config.INPUT_FILE_PATTERN, timestamp)
            with open(input_file, 'w', encoding='utf-8') as f:
                json.dump(input_data, f, ensure_ascii=False, indent=2)

        logger.info(f"开始仿真 {sim_id}")

        try:
            if _HAS_DIRECT_IMPORT:
                # 直接调用模式：在线程池中运行以支持超时控制
                future = _executor.submit(
                    SimulationManager._call_simulation_direct,
                    input_data, sim_id
                )
                output_data = future.result(timeout=Config.SIMULATION_TIMEOUT)
                call_mode = "direct"
            else:
                # 子进程回退模式
                output_data = SimulationManager._call_simulation_subprocess(
                    input_data, sim_id, timestamp
                )
                call_mode = "subprocess"

            elapsed = output_data.get('meta', {}).get('execution_time', 0)
            logger.info(f"仿真完成 {sim_id}, 模式={call_mode}, 耗时={elapsed:.3f}秒")

            return {
                'status': 'success',
                'sim_id': sim_id,
                'data': output_data,
                'execution_time': elapsed,
                'call_mode': call_mode
            }

        except FutureTimeoutError:
            logger.error(f"仿真超时 {sim_id}")
            return {
                'status': 'error',
                'sim_id': sim_id,
                'error': f'仿真超时（超过{Config.SIMULATION_TIMEOUT}秒）'
            }
        except Exception as e:
            logger.error(f"仿真失败 {sim_id}: {e}")

            # 直接调用失败时尝试子进程回退
            if _HAS_DIRECT_IMPORT and Config.USE_SUBPROCESS_FALLBACK:
                logger.info(f"直接调用失败，尝试子进程回退 {sim_id}")
                try:
                    return SimulationManager._run_with_subprocess_fallback(
                        input_data, sim_id, timestamp
                    )
                except Exception as fallback_e:
                    logger.error(f"回退也失败 {sim_id}: {fallback_e}")

            return {
                'status': 'error',
                'sim_id': sim_id,
                'error': f'仿真异常: {str(e)}'
            }

    @staticmethod
    def _run_with_subprocess_fallback(input_data, sim_id, timestamp):
        """子进程回退包装"""
        import subprocess
        output_data = SimulationManager._call_simulation_subprocess(
            input_data, sim_id, timestamp
        )
        elapsed = output_data.get('meta', {}).get('execution_time', 0)
        return {
            'status': 'success',
            'sim_id': sim_id,
            'data': output_data,
            'execution_time': elapsed,
            'call_mode': 'subprocess_fallback'
        }

    @staticmethod
    def store_result(sim_id: str, result_data: Dict[str, Any]):
        """存储仿真结果"""
        with results_lock:
            # 存储结果
            simulation_results[sim_id] = result_data

            # 更新最新结果列表
            if sim_id not in latest_results:
                latest_results.append(sim_id)

            # 保持列表长度
            if len(latest_results) > Config.MAX_RESULTS_STORED:
                oldest_id = latest_results.pop(0)
                if oldest_id in simulation_results:
                    del simulation_results[oldest_id]

    @staticmethod
    def cleanup_old_results():
        """清理过期的仿真结果"""
        current_time = time.time()
        to_remove = []

        with results_lock:
            for sim_id, result_data in simulation_results.items():
                created_time = result_data.get('meta', {}).get('timestamp')
                if created_time:
                    # 解析时间（如果有时间戳）
                    try:
                        created_dt = datetime.fromisoformat(created_time.replace('Z', '+00:00'))
                        age = current_time - created_dt.timestamp()
                        if age > Config.MAX_RESULTS_AGE:
                            to_remove.append(sim_id)
                    except (ValueError, TypeError):
                        # 如果时间格式不对，跳过
                        pass

            for sim_id in to_remove:
                del simulation_results[sim_id]
                if sim_id in latest_results:
                    latest_results.remove(sim_id)

            if to_remove:
                logger.info(f"清理了 {len(to_remove)} 条过期结果")


@app.route('/api/status', methods=['GET'])
def get_status():
    """获取服务器状态"""
    cleanup_thread = threading.Thread(target=SimulationManager.cleanup_old_results)
    cleanup_thread.daemon = True
    cleanup_thread.start()

    with results_lock:
        return jsonify({
            'status': 'running',
            'server_time': datetime.now().isoformat(),
            'simulation_count': len(simulation_results),
            'latest_results': latest_results[-10:],  # 最近10个结果
            'config': {
                'host': Config.HOST,
                'port': Config.PORT,
                'max_results_stored': Config.MAX_RESULTS_STORED,
                'simulation_timeout': Config.SIMULATION_TIMEOUT
            }
        })


@app.route('/api/simulate', methods=['POST'])
def run_simulation():
    """运行仿真"""
    try:
        # 获取请求数据
        if not request.is_json:
            return jsonify({'status': 'error', 'error': '请求必须是JSON格式'}), 400

        input_data = request.get_json()

        # 验证基本数据结构
        if not isinstance(input_data, dict):
            return jsonify({'status': 'error', 'error': '输入数据必须是JSON对象'}), 400

        # 运行仿真
        result = SimulationManager.run_simulation(input_data)

        # 存储成功的结果
        if result['status'] == 'success':
            SimulationManager.store_result(result['sim_id'], result['data'])

        return jsonify(result)

    except Exception as e:
        logger.error(f"API请求异常: {str(e)}")
        return jsonify({'status': 'error', 'error': f'服务器异常: {str(e)}'}), 500


@app.route('/api/results/<sim_id>', methods=['GET'])
def get_result(sim_id: str):
    """获取指定仿真结果"""
    with results_lock:
        if sim_id in simulation_results:
            return jsonify(simulation_results[sim_id])
        else:
            return jsonify({'status': 'error', 'error': f'仿真ID不存在: {sim_id}'}), 404


@app.route('/api/results', methods=['GET'])
def list_results():
    """列出所有仿真结果"""
    with results_lock:
        result_list = []
        for sim_id in latest_results[-50:]:  # 最多显示最近50个
            result_data = simulation_results.get(sim_id)
            if result_data:
                meta = result_data.get('meta', {})
                result_list.append({
                    'sim_id': sim_id,
                    'timestamp': meta.get('timestamp', ''),
                    'status': meta.get('status', 'unknown'),
                    'tasks_processed': len(result_data.get('task_results', [])),
                    'execution_time': meta.get('execution_time', 0)
                })

        return jsonify({
            'count': len(result_list),
            'results': result_list
        })


@app.route('/api/test', methods=['GET'])
def test_simulation():
    """测试接口，运行预定义的测试仿真"""
    try:
        # 从示例文件加载测试数据
        test_file = Config.PROJECT_ROOT / 'examples' / 'test_simple.json'
        if test_file.exists():
            with open(test_file, 'r', encoding='utf-8') as f:
                test_data = json.load(f)

            # 修改sim_id以区分测试
            test_data['meta']['sim_id'] = f"test_{datetime.now().strftime('%H%M%S')}"

            result = SimulationManager.run_simulation(test_data)

            if result['status'] == 'success':
                SimulationManager.store_result(result['sim_id'], result['data'])
                return jsonify({
                    'status': 'success',
                    'message': '测试仿真运行成功',
                    'sim_id': result['sim_id'],
                    'test_data_source': str(test_file)
                })

        return jsonify({'status': 'error', 'error': '测试文件不存在'}), 404

    except Exception as e:
        logger.error(f"测试仿真异常: {str(e)}")
        return jsonify({'status': 'error', 'error': f'测试异常: {str(e)}'}), 500


@app.route('/api/docs', methods=['GET'])
def get_api_docs():
    """获取API文档"""
    docs = {
        'endpoints': {
            'GET /api/status': '获取服务器状态',
            'POST /api/simulate': '运行物流仿真（需JSON输入）',
            'GET /api/results/<sim_id>': '获取指定仿真结果',
            'GET /api/results': '列出所有仿真结果',
            'GET /api/test': '运行测试仿真',
            'GET /api/docs': '获取此API文档'
        },
        'input_format': {
            'meta': {'sim_id': '仿真唯一标识', 'timestamp': '时间戳'},
            'network': {'nodes': '节点列表', 'edges': '边列表'},
            'inventory': '库存字典，格式：{节点ID: {supplies: {...}, equipment: {...}}}',
            'fleet_templates': '运力模板字典',
            'tasks': '任务列表',
            'global_modifiers': '全局修正因子'
        },
        'output_format': {
            'meta': '仿真元数据',
            'task_results': '任务执行结果',
            'updated_inventory': '更新后的库存',
            'fleet_status': '运力状态',
            'pending_tasks': '等待处理的任务',
            'logs': '执行日志'
        }
    }
    return jsonify(docs)


@app.errorhandler(404)
def not_found(error):
    """处理404错误"""
    return jsonify({'status': 'error', 'error': '请求的API端点不存在'}), 404


@app.errorhandler(500)
def internal_error(error):
    """处理500错误"""
    logger.error(f"服务器内部错误: {str(error)}")
    return jsonify({'status': 'error', 'error': '服务器内部错误'}), 500


def cleanup_on_exit():
    """退出时清理临时文件"""
    try:
        # 清理临时目录（可选，可根据需求调整）
        # 注意：实际应用中可能需要保留临时文件用于调试
        logger.info("执行退出清理...")
    except Exception as e:
        logger.error(f"清理异常: {str(e)}")


if __name__ == '__main__':
    # 注册退出时的清理函数
    import atexit
    atexit.register(cleanup_on_exit)

    # 确保目录存在
    Config.ensure_directories()

    logger.info(f"启动物流仿真WEB服务器 (v1.0)")
    logger.info(f"监听地址: http://{Config.HOST}:{Config.PORT}")
    logger.info("按 Ctrl+C 停止服务器")

    try:
        app.run(
            host=Config.HOST,
            port=Config.PORT,
            debug=Config.DEBUG,
            threaded=True
        )
    except KeyboardInterrupt:
        logger.info("服务器停止")
    except Exception as e:
        logger.error(f"服务器启动失败: {str(e)}")
        raise