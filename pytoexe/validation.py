import argparse
import json
import logging
import os


def argparse_file_exists(file_path):
    """校验文件是否存在。"""
    if not os.path.isfile(file_path):
        raise argparse.ArgumentTypeError("文件不存在：{}".format(file_path))

    return os.path.abspath(file_path)


def argparse_file_json(file_path):
    """校验文件是否为可解析的 JSON 配置。"""
    if not os.path.isfile(file_path):
        raise argparse.ArgumentTypeError("配置文件不存在：{}".format(file_path))

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
    except json.decoder.JSONDecodeError:
        raise argparse.ArgumentTypeError("配置文件内容不是合法的 JSON")
    except Exception as e:
        raise argparse.ArgumentTypeError("无法读取配置文件：\n" + str(e))

    return data


def argparse_logging_level(level):
    """校验日志等级。"""
    if hasattr(logging, level.upper()):
        return level.upper()
    raise argparse.ArgumentTypeError("无效的日志等级：" + str(level))


def parse_python_version(version_string):
    """把版本字符串解析成三元组，无法解析时返回 None。"""
    try:
        parts = [int(p) for p in str(version_string).split(".")[:3]]
    except (ValueError, TypeError):
        return None
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)
