import os
import time
from multiprocessing import Process, Queue
from worker import run_worker, INPUT_DIR, OUTPUT_DIR

MAX_WORKERS = 10
CHAR_DOT_THRESHOLD = 32
CHAR_PER_LINE = 70


def main():
    msg_queue = Queue()
    processes = []
    # 记录每个 PID 的上下文
    ctx = {}
    points = 0

    print(f"🚀 集群启动 | 并发: {MAX_WORKERS}")

    while True:
        processes = [p for p in processes if p.is_alive()]

        # 扫描未处理任务
        done_files = [f.stem for f in OUTPUT_DIR.glob("*.txt")]
        all_pdfs = [f for f in INPUT_DIR.glob("*.pdf") if f.stem not in done_files]

        if len(all_pdfs) > 0 and len(processes) < MAX_WORKERS:
            p = Process(target=run_worker, args=(msg_queue,))
            p.start()
            processes.append(p)

        while not msg_queue.empty():
            msg = msg_queue.get()
            pid = msg['pid']
            m_type = msg['type']
            file = msg.get('file', 'Unknown')

            if pid not in ctx:
                ctx[pid] = {"count": 0, "last_mode": ""}

            if m_type == "status":
                print(f"\n[进程 {pid}] 🛰️  [{file}] 状态切换 -> {msg['msg']}")

            elif m_type == "reasoning":
                if ctx[pid]["last_mode"] != "THINK":
                    print(f"\n[进程 {pid}] 🧠 [{file}] 正在思考 ", end="", flush=True)
                    ctx[pid]["last_mode"] = "THINK"
                print("~", end="", flush=True)

            elif m_type == "content":
                if ctx[pid]["last_mode"] != "WRITE":
                    print(f"\n[进程 {pid}] ✍️  [{file}] 正在输出 ", end="", flush=True)
                    ctx[pid]["last_mode"] = "WRITE"

                ctx[pid]["count"] += len(msg['content'])
                if ctx[pid]["count"] >= CHAR_DOT_THRESHOLD:
                    print(".", end="", flush=True)
                    points += 1
                    if points >= CHAR_PER_LINE:
                        points = 0
                        print("\n")
                    ctx[pid]["count"] = 0

            elif m_type == "done":
                print(f"\n[进程 {pid}] ✅ 完成: {file}")
                if pid in ctx: del ctx[pid]

            elif m_type == "error":
                print(f"\n[进程 {pid}] ❌ 错误: {file} | 原因: {msg['msg']}")

        if not all_pdfs and not processes:
            print("\n🏁 任务全部处理完毕。")
            break

        time.sleep(0.5)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n🛑 停止。")