# -*- coding: utf-8 -*-
import sys, io, json, datetime
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

args = sys.argv[1:] if len(sys.argv) > 1 else ["无参数"]
result = {
    "status": "success",
    "message": "Python 脚本调用成功！",
    "input_args": args,
    "python_version": sys.version.split(" ")[0],
    "run_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
}
print(json.dumps(result, ensure_ascii=False))
input()