import os
import sys
import json
import requests

# 尽量统一 UTF-8 输出，减少 Windows / n8n 环境下的乱码问题
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass


def analyze_product_image(image_url):
    # 1) 从环境变量读取 DashScope API Key
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        raise RuntimeError("Missing environment variable: DASHSCOPE_API_KEY")

    # 2) 将提示词直接写死在代码中
    prompt_text = """你是一位跨境电商视觉分析专家，专注于 Amazon 商品图片分析。
请分析这张商品主图，从电商转化率角度评估，返回严格 JSON（注意：返回文字尽量用中文）：

{
    "dominant_colors": ["主色1", "主色2"],
    "style_tags": ["标签"],
    "target_audience": "目标人群一句话描述",
    "visual_quality_score": 【0-10浮点数，保留1位小数】,
    "selling_point_from_image": "从图片中能看出的核心卖点",
    "competitor_similarity": "与哪类竞品视觉风格相似"
}

style_tags 从以下选择：
极简/复古/可爱/科技/奢华/户外/北欧/日系/美式/工业

评分标准：
- 1-3分：图片模糊、背景杂乱、产品不突出
- 4-6分：图片清晰但无特色
- 7-8分：构图专业、风格明确
- 9-10分：视觉冲击力强、能直接促成购买

硬性规则： 1. visual_quality_score 根据图片真实质量独立评估，严禁持续输出相同分值； 2. style_tags 只能使用给定标签，不能自创； 3. 仅返回纯净JSON，不要任何解释、前言、markdown标记。"""

    # 3) 调用 DashScope 兼容 OpenAI 的多模态接口
    resp = requests.post(
        "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        json={
            "model": "qwen3.8-flash",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": image_url
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt_text
                        }
                    ]
                }
            ],
            "temperature": 0.2
        },
        timeout=120
    )

    # 4) HTTP 出错直接抛异常
    resp.raise_for_status()

    # 5) 解析返回结果
    result = resp.json()

    # 6) 取出模型输出内容
    if "choices" not in result or not result["choices"]:
        raise RuntimeError(f"Unexpected API response: {result}")

    content = result["choices"][0]["message"]["content"].strip()

    # 7) 尝试把模型输出解析为 JSON
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        cleaned = content.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        parsed = json.loads(cleaned)

    return parsed, result


def main():
    # 1) n8n 通过命令行传入图片 URL
    #    argv[1] = image_url
    if len(sys.argv) < 2:
        error_output = {
            "success": False,
            "error": "Usage: python script.py <image_url>"
        }
        print(json.dumps(error_output, ensure_ascii=True))
        sys.exit(1)

    image_url = sys.argv[1]

    try:
        # 2) 调用视觉分析接口
        parsed, raw_result = analyze_product_image(image_url)

        # 3) 输出给 n8n 直接接收
        output = {
            "success": True,
            "image_url": image_url,
            "analysis": parsed,
            "raw_result": raw_result
        }

        print(json.dumps(output, ensure_ascii=True))
        sys.exit(0)

    except Exception as e:
        # 4) 出错时也输出结构化 JSON，便于 n8n 排查
        error_output = {
            "success": False,
            "error": str(e),
            "image_url": image_url
        }
        print(json.dumps(error_output, ensure_ascii=True))
        print(json.dumps(error_output, ensure_ascii=True), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
