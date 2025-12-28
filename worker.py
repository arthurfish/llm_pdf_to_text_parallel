import os
import time
import json
import requests
from pathlib import Path

API_KEY = os.environ.get("ARK_API_KEY")
BASE_URL = os.environ.get("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3")
MODEL_ID = os.environ.get("MODEL_ID", "doubao-seed-1-6-251015")

INPUT_DIR = Path("./input")
OUTPUT_DIR = Path("./output")
LOCK_DIR = Path("./locks")


def process_pdf(pdf_path, q):
    headers = {'Authorization': f'Bearer {API_KEY}'}
    file_name = pdf_path.name

    # 1. 上传
    q.put({"type": "status", "pid": os.getpid(), "file": file_name, "msg": "UPLOADING"})
    with open(pdf_path, 'rb') as f:
        res = requests.post(f"{BASE_URL}/files", headers=headers,
                            files={'purpose': (None, 'user_data'), 'file': f}).json()
    file_id = res.get('id')
    if not file_id: raise Exception("Upload failed, no fileId received.")

    # 2. 激活 (对齐 TypeScript waitForFileActive 逻辑)
    q.put({"type": "status", "pid": os.getpid(), "file": file_name, "msg": "AWAITING_ACTIVE"})
    while True:
        status_res = requests.get(f"{BASE_URL}/files/{file_id}", headers=headers).json()
        status = status_res.get('status')
        if status == 'active': break
        if status == 'error': raise Exception("File status error on server")
        time.sleep(5)  # 对齐 TS 的 5秒间隔

    # 3. 推理 (对齐 TypeScript streamResponse 逻辑)
    q.put({"type": "status", "pid": os.getpid(), "file": file_name, "msg": "PROCESSING_OCR"})

    # 注意：这里使用的是 /responses 接口
    payload = {
        "model": MODEL_ID,
        "input": [
            {
                "role": "user",
                "content": [
                    {"type": "input_file", "file_id": file_id},
                    {"type": "input_text", "text": "以对原教学课件的精确识别为目的，尽可能精确无误的识别这个课件中的全部内容。你的输出内容要包含且仅包含精准的识别结果"}
                ]
            }
        ],
        "stream": True
    }

    output_file = OUTPUT_DIR / f"{pdf_path.stem}.txt"

    with requests.post(f"{BASE_URL}/responses", headers=headers, json=payload, stream=True) as r:
        if r.status_code != 200:
            raise Exception(f"API Error: {r.status_code} - {r.text}")

        with open(output_file, "w", encoding="utf-8") as f:
            for line in r.iter_lines():
                if not line: continue
                line_str = line.decode('utf-8').strip()
                if not line_str.startswith('data: '): continue

                json_str = line_str.replace('data: ', '').strip()
                if json_str == '[DONE]': break

                try:
                    data = json.loads(json_str)
                    # 按照你的 TS 代码逻辑：处理 response.output_text.delta
                    if data.get('type') == 'response.output_text.delta' and 'delta' in data:
                        text = data['delta']
                        f.write(text)
                        q.put({"type": "content", "pid": os.getpid(), "file": file_name, "content": text})

                    # 如果 API 支持 reasoning 字段
                    elif data.get('type') == 'response.reasoning.delta' or 'reasoning_content' in data:
                        reasoning = data.get('reasoning_content') or data.get('delta', '')
                        q.put({"type": "reasoning", "pid": os.getpid(), "file": file_name, "content": reasoning})
                except:
                    continue


def run_worker(q):
    while True:
        pdf_files = list(INPUT_DIR.glob("*.pdf"))
        task = None
        for pdf in pdf_files:
            if not (OUTPUT_DIR / f"{pdf.stem}.txt").exists() and not (LOCK_DIR / f"{pdf.name}.lock").exists():
                try:
                    fd = os.open(LOCK_DIR / f"{pdf.name}.lock", os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                    os.close(fd)
                    task = pdf
                    break
                except FileExistsError:
                    continue

        if not task: break

        try:
            process_pdf(task, q)
            q.put({"type": "done", "pid": os.getpid(), "file": task.name})
        except Exception as e:
            q.put({"type": "error", "pid": os.getpid(), "file": task.name, "msg": str(e)})
        finally:
            lock_file = LOCK_DIR / f"{task.name}.lock"
            if lock_file.exists(): os.remove(lock_file)