"""图形界面示例：打包时选择“隐藏控制台”。"""

import tkinter as tk
from tkinter import messagebox


def main():
    root = tk.Tk()
    root.title("pytoexe 示例程序")
    root.geometry("360x220")

    title = tk.Label(root, text="pytoexe", font=("Microsoft YaHei", 22))
    title.pack(pady=20)

    subtitle = tk.Label(root, text="Python 一键打包工具 · by ETC")
    subtitle.pack()

    tk.Button(root, text="点我", width=18, command=lambda: messagebox.showinfo("提示", "打包成功！")).pack(pady=24)

    root.mainloop()


if __name__ == "__main__":
    main()
