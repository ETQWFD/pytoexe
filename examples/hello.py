"""最简单的示例：打包后在命令行里问候使用者。"""

import argparse
import sys


def main():
    parser = argparse.ArgumentParser(description="pytoexe 打包示例")
    parser.add_argument("--name", default="世界", help="要问候的对象")
    args = parser.parse_args()

    print("你好，{}！".format(args.name))
    print("当前 Python：{}".format(sys.version.split()[0]))
    print("这个程序由 pytoexe 打包生成。")
    input("按回车键退出…")


if __name__ == "__main__":
    main()
