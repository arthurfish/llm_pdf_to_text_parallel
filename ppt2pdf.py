import os
import comtypes.client
import tkinter as tk
from tkinter import filedialog

def init_powerpoint():
    try:
        powerpoint = comtypes.client.CreateObject("PowerPoint.Application")
        # 保持窗口最小化/可见，防止部分版本报错，但不会干扰操作
        powerpoint.Visible = 1 
        return powerpoint
    except Exception as e:
        print(f"初始化 PPT 失败: {e}")
        return None

def ppt_to_pdf(powerpoint, input_path, output_path):
    format_type = 32  # PDF 格式代码
    try:
        # 打开PPT
        deck = powerpoint.Presentations.Open(input_path, WithWindow=False)
        # 保存为PDF
        deck.SaveAs(output_path, format_type)
        # 关闭PPT
        deck.Close()
        return True
    except Exception as e:
        print(f"  [Error] 转换出错: {str(e)}")
        # 尝试强制关闭可能卡住的文档
        try:
            deck.Close()
        except:
            pass
        return False

def process_folder(powerpoint, root_folder):
    count = 0
    print(f"\n正在扫描文件夹及其子文件夹: {root_folder} ...")

    # os.walk 会像树根一样遍历所有子目录
    for root, dirs, files in os.walk(root_folder):
        for filename in files:
            # 过滤 PPT 文件，并排除临时文件(以 ~$ 开头)
            if filename.endswith(('.ppt', '.pptx')) and not filename.startswith('~$'):
                
                input_path = os.path.join(root, filename)
                
                # 输出文件名也放在对应的子文件夹里
                output_filename = os.path.splitext(filename)[0] + ".pdf"
                output_path = os.path.join(root, output_filename)

                if os.path.exists(output_path):
                    print(f"[跳过] {filename} (PDF已存在)")
                    continue

                print(f"正在转换: {filename}")
                success = ppt_to_pdf(powerpoint, os.path.abspath(input_path), os.path.abspath(output_path))
                if success:
                    count += 1
    return count

def main():
    print("=== PPT 转 PDF 批量工具 (支持子文件夹/拖拽/循环) ===")
    
    # 启动 PPT 程序 (只启动一次，提高效率)
    ppt_app = init_powerpoint()
    if not ppt_app:
        return

    # 创建隐藏的 tkinter 根窗口用于弹窗
    tk_root = tk.Tk()
    tk_root.withdraw()

    while True:
        print("\n" + "="*50)
        print("请提供文件夹路径：")
        print("1. [拖拽文件夹] 到这里，然后按回车")
        print("2. [直接按回车] 弹出选择窗口")
        print("3. 输入 [q] 退出程序")
        
        user_input = input(">>> ").strip()

        folder_path = ""

        # 判断用户操作
        if user_input.lower() == 'q':
            break
        
        elif user_input == "":
            # 用户直接回车，弹出选择框
            print("正在打开选择窗口...")
            folder_path = filedialog.askdirectory(title="请选择包含PPT的文件夹")
            if not folder_path:
                print("未选择文件夹，请重新操作。")
                continue
        else:
            # 用户拖拽了文件夹（去除两端可能存在的引号）
            folder_path = user_input.strip(' "\'')

        # 检查路径有效性
        if os.path.exists(folder_path):
            total_converted = process_folder(ppt_app, folder_path)
            print(f"\n本次任务完成！共转换了 {total_converted} 个文件。")
        else:
            print(f"错误：找不到路径 [{folder_path}]，请检查。")

    # 退出循环后，关闭 PPT
    print("正在清理资源...")
    try:
        ppt_app.Quit()
    except:
        pass
    print("程序已退出。")

if __name__ == "__main__":
    main()