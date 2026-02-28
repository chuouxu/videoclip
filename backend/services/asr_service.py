import asyncio
import json
import os
import time
import uuid
from pathlib import Path

import oss2
from aliyunsdkcore.client import AcsClient
from aliyunsdkcore.request import CommonRequest

from config import (
    ALIYUN_ASR_AK_ID,
    ALIYUN_ASR_AK_SECRET,
    ALIYUN_ASR_APPKEY,
    ALIYUN_OSS_AK_ID,
    ALIYUN_OSS_AK_SECRET,
    ALIYUN_OSS_BUCKET,
    ALIYUN_OSS_ENDPOINT,
    TEMP_DIR,
)
from models import Sentence
from services.ffmpeg_service import extract_audio


def _upload_to_oss(local_file_path: str) -> str:
    """Upload a local file to Alibaba Cloud OSS and return a signed URL for ASR access."""
    auth = oss2.Auth(ALIYUN_OSS_AK_ID, ALIYUN_OSS_AK_SECRET)
    bucket = oss2.Bucket(auth, f"https://{ALIYUN_OSS_ENDPOINT}", ALIYUN_OSS_BUCKET)

    filename = Path(local_file_path).name
    oss_key = f"xclip_asr/{uuid.uuid4().hex[:8]}_{filename}"

    bucket.put_object_from_file(oss_key, local_file_path)

    # Generate a signed URL valid for 12 hours (ASR needs HTTP-accessible URL)
    signed_url = bucket.sign_url("GET", oss_key, 12 * 3600)
    return signed_url


def _delete_from_oss(oss_key: str) -> None:
    """Delete a file from OSS after ASR is done."""
    try:
        auth = oss2.Auth(ALIYUN_OSS_AK_ID, ALIYUN_OSS_AK_SECRET)
        bucket = oss2.Bucket(auth, f"https://{ALIYUN_OSS_ENDPOINT}", ALIYUN_OSS_BUCKET)
        bucket.delete_object(oss_key)
    except Exception:
        pass


def _submit_asr_task(file_url: str) -> str:
    """Submit a file transcription task to Alibaba Cloud ASR and return the task ID."""
    region_id = "cn-shanghai"
    product = "nls-filetrans"
    domain = "filetrans.cn-shanghai.aliyuncs.com"
    api_version = "2018-08-17"

    client = AcsClient(ALIYUN_ASR_AK_ID, ALIYUN_ASR_AK_SECRET, region_id)

    post_request = CommonRequest()
    post_request.set_domain(domain)
    post_request.set_version(api_version)
    post_request.set_product(product)
    post_request.set_action_name("SubmitTask")
    post_request.set_method("POST")

    task_params = {
        "appkey": ALIYUN_ASR_APPKEY,
        "file_link": file_url,
        "version": "4.0",
        "enable_words": False,
        "enable_sample_rate_adaptive": True,
    }
    post_request.add_body_params("Task", json.dumps(task_params))

    response = client.do_action_with_exception(post_request)
    response_data = json.loads(response)

    if response_data.get("StatusText") != "SUCCESS":
        raise RuntimeError(
            f"ASR task submission failed: {response_data.get('StatusText', 'UNKNOWN')} - "
            f"StatusCode: {response_data.get('StatusCode', 'N/A')}"
        )

    task_id = response_data["TaskId"]
    return task_id


def _poll_asr_result(task_id: str, max_wait_seconds: int = 3600) -> dict:
    """Poll for ASR task result until completion or timeout."""
    region_id = "cn-shanghai"
    product = "nls-filetrans"
    domain = "filetrans.cn-shanghai.aliyuncs.com"
    api_version = "2018-08-17"

    client = AcsClient(ALIYUN_ASR_AK_ID, ALIYUN_ASR_AK_SECRET, region_id)

    get_request = CommonRequest()
    get_request.set_domain(domain)
    get_request.set_version(api_version)
    get_request.set_product(product)
    get_request.set_action_name("GetTaskResult")
    get_request.set_method("GET")
    get_request.add_query_param("TaskId", task_id)

    elapsed = 0
    poll_interval = 5

    while elapsed < max_wait_seconds:
        response = client.do_action_with_exception(get_request)
        response_data = json.loads(response)
        status = response_data.get("StatusText", "")

        if status in ("RUNNING", "QUEUEING"):
            time.sleep(poll_interval)
            elapsed += poll_interval
            # Gradually increase poll interval to avoid hitting QPS limits
            if elapsed > 60:
                poll_interval = 10
            continue

        if status == "SUCCESS" or status == "SUCCESS_WITH_NO_VALID_FRAGMENT":
            return response_data

        raise RuntimeError(
            f"ASR task failed with status: {status} - "
            f"StatusCode: {response_data.get('StatusCode', 'N/A')}"
        )

    raise RuntimeError(f"ASR task timed out after {max_wait_seconds} seconds")


def _parse_asr_result(asr_response: dict) -> list[Sentence]:
    """Parse Alibaba Cloud ASR response into Sentence objects."""
    sentences: list[Sentence] = []
    result = asr_response.get("Result", {})
    sentence_list = result.get("Sentences", [])

    for idx, sentence_data in enumerate(sentence_list):
        text = sentence_data.get("Text", "").strip()
        if not text:
            continue

        # Alibaba Cloud ASR returns times in milliseconds, convert to seconds
        begin_time_ms = sentence_data.get("BeginTime", 0)
        end_time_ms = sentence_data.get("EndTime", 0)

        sentence = Sentence(
            index=idx,
            text=text,
            start_time=begin_time_ms / 1000.0,
            end_time=end_time_ms / 1000.0,
        )
        sentences.append(sentence)

    return sentences


async def run_asr(video_path: str) -> list[Sentence]:
    """Full ASR pipeline using Alibaba Cloud:
    1. Extract audio from video
    2. Upload audio to OSS
    3. Submit ASR task
    4. Poll for results
    5. Parse sentences
    6. Clean up temp files
    """
    # Step 1: Extract audio from video as WAV
    audio_path = str(TEMP_DIR / f"asr_audio_{uuid.uuid4().hex[:8]}.wav")
    await extract_audio(video_path, audio_path)

    # Step 2: Upload audio to OSS (run in thread to avoid blocking)
    loop = asyncio.get_event_loop()
    file_url = await loop.run_in_executor(None, _upload_to_oss, audio_path)

    # Step 3: Submit ASR task (run in thread)
    asr_task_id = await loop.run_in_executor(None, _submit_asr_task, file_url)

    # Step 4: Poll for results (run in thread since it blocks with sleep)
    asr_response = await loop.run_in_executor(None, _poll_asr_result, asr_task_id)

    # Step 5: Parse sentences
    sentences = _parse_asr_result(asr_response)

    # Re-index sentences sequentially
    for idx, sentence in enumerate(sentences):
        sentence.index = idx

    # Step 6: Clean up local temp audio file
    try:
        os.remove(audio_path)
    except OSError:
        pass

    return sentences
