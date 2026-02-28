import json
import re
import uuid

import httpx

from config import ANTCHAT_API_KEY, ANTCHAT_BASE_URL, ANTCHAT_MODEL, TARGET_CLIP_DURATION_SECONDS
from models import Sentence, Clip


async def _call_antchat(
    messages: list[dict],
    temperature: float = 0.3,
) -> str:
    """Call AntChat API (OpenAI-compatible) and return the assistant's response text."""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {ANTCHAT_API_KEY}",
        "SOFA-TraceId": uuid.uuid4().hex,
        "SOFA-RpcId": "0.1",
    }

    payload = {
        "model": ANTCHAT_MODEL,
        "messages": messages,
        "temperature": temperature,
    }

    async with httpx.AsyncClient(timeout=300.0) as client:
        response = await client.post(
            ANTCHAT_BASE_URL,
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
        result = response.json()

    choices = result.get("choices", [])
    if not choices:
        raise RuntimeError(f"AntChat returned no choices: {result}")

    content = choices[0].get("message", {}).get("content", "")
    if not content:
        raise RuntimeError(f"AntChat returned empty content: {result}")

    return content


def _build_split_prompt(sentences: list[Sentence]) -> str:
    sentence_list_text = "\n".join(
        f"[{s.index}] ({s.start_time:.1f}s - {s.end_time:.1f}s): {s.text}"
        for s in sentences
    )

    return f"""你是一个专业的视频剪辑助手。下面是一段视频的逐句转写文本，每句带有序号和时间戳。

请将这些句子分组切割成多个片段（clip），每个片段时长大约 {TARGET_CLIP_DURATION_SECONDS} 秒（1分钟左右），允许在 40-90 秒之间浮动。

切割规则：
1. 必须以句子为最小切割单位，不能在句子中间切割
2. 尽量在语义自然断点处切割（话题转换、段落结束等）
3. 每个片段应该是一个相对完整的内容段落
4. 使用句子的序号（index）来标记每个片段的起止

转写文本：
{sentence_list_text}

请严格按照以下 JSON 格式返回结果，不要添加任何其他文字：
[
  {{
    "clip_index": 0,
    "sentence_start_index": 0,
    "sentence_end_index": 5
  }},
  {{
    "clip_index": 1,
    "sentence_start_index": 6,
    "sentence_end_index": 12
  }}
]

其中 sentence_start_index 和 sentence_end_index 都是包含的（inclusive）。"""


def _build_title_prompt(clip_text: str) -> str:
    return f"""你是一个专业的短视频标题创作者。根据以下视频片段的文字内容，生成一个吸引人的短视频标题。

要求：
1. 标题长度必须在 10 个字以内（含标点）
2. 要简短有力，能引起观众点击欲望
3. 准确概括核心要点
4. 只返回标题文字，不要加引号、emoji或其他格式

视频内容：
{clip_text}"""


def _parse_json_from_response(text: str) -> list:
    """Extract JSON array from LLM response, handling markdown code blocks."""
    json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if json_match:
        return json.loads(json_match.group(1).strip())

    bracket_match = re.search(r"\[[\s\S]*\]", text)
    if bracket_match:
        return json.loads(bracket_match.group(0))

    return json.loads(text)


async def ai_split_sentences(sentences: list[Sentence]) -> list[Clip]:
    """Use AntChat AI to intelligently split sentences into ~1min clips."""
    prompt = _build_split_prompt(sentences)

    result_text = await _call_antchat(
        messages=[
            {"role": "system", "content": "你是一个专业的视频剪辑助手，擅长根据内容语义进行视频切割。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
    )

    split_plan = _parse_json_from_response(result_text)

    sentence_map = {s.index: s for s in sentences}
    clips: list[Clip] = []

    for plan in split_plan:
        start_idx = plan["sentence_start_index"]
        end_idx = plan["sentence_end_index"]

        clip_sentences = [
            sentence_map[i]
            for i in range(start_idx, end_idx + 1)
            if i in sentence_map
        ]

        if not clip_sentences:
            continue

        clip_start = clip_sentences[0].start_time
        clip_end = clip_sentences[-1].end_time

        clip = Clip(
            clip_index=plan["clip_index"],
            sentences=clip_sentences,
            start_time=clip_start,
            end_time=clip_end,
            duration=clip_end - clip_start,
        )
        clips.append(clip)

    return clips


async def generate_title(clip: Clip) -> str:
    """Generate an attractive title for a video clip using AntChat AI."""
    clip_text = " ".join(s.text for s in clip.sentences)
    prompt = _build_title_prompt(clip_text)

    title = await _call_antchat(
        messages=[
            {"role": "system", "content": "你是一个专业的短视频标题创作者。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.7,
    )

    title = title.strip().strip('"').strip("'")
    return title


async def generate_titles_for_clips(clips: list[Clip]) -> list[Clip]:
    """Generate titles for all clips using AntChat AI."""
    for clip in clips:
        clip.title = await generate_title(clip)
    return clips
