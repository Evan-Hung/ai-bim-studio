"""配置加载模块。

用于加载 configs/base_config.yaml 并解析为字典或属性访问对象。
"""

import os
import yaml
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

def load_yaml_config(config_path: str | Path = None) -> dict:
    """加载 YAML 配置文件。"""
    if config_path is None:
        # 默认寻找项目根目录下的 configs/base_config.yaml
        config_path = Path(__file__).parent.parent / "configs" / "base_config.yaml"
    
    config_path = Path(config_path)
    if not config_path.exists():
        logger.warning(f"Config file {config_path} not found, returning empty dict.")
        return {}
        
    with open(config_path, "r", encoding="utf-8") as f:
        try:
            return yaml.safe_load(f)
        except Exception as e:
            logger.error(f"Failed to parse config file: {e}")
            return {}
