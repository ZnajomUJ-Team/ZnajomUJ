import platform
import random
from datetime import datetime
from pathlib import Path
from time import perf_counter

import torch
from sentence_transformers import SentenceTransformer
from transformers import BitsAndBytesConfig

from research.tools import load_questions, write_results_to_excel

EXPERIMENT_DIR = Path(__file__).resolve().parent
DATASET_PATH = EXPERIMENT_DIR.parents[1] / "data" / "benchmark.json"
RESULTS_DIR = EXPERIMENT_DIR / "results"
MODEL_NAME = "Qwen/Qwen3-Embedding-8B"
USE_INT8 = True
INT8_SKIP_MODULES = ["gate_proj", "up_proj", "down_proj"]
BATCH_SIZE = 8
PARTICIPANT_COUNTS = [100, 500, 1000]
REPEATS = 3
SAMPLING_SEED = 2137
PROMPT = ""


def encode(model, answers):
    return model.encode(
        answers,
        prompt=PROMPT,
        normalize_embeddings=True,
        convert_to_numpy=True,
        batch_size=BATCH_SIZE,
        show_progress_bar=False,
    )


def main():
    questions, errors = load_questions(DATASET_PATH)
    if errors:
        raise errors[0]
    
    answers_by_question = [
        {answer["id"]: answer["text"] for answer in question["answers"]}
        for question in questions
    ]
    participant_ids = sorted(answers_by_question[0])
    expected_ids = set(participant_ids)
    for question, answers in zip(questions, answers_by_question):
        if answers.keys() != expected_ids:
            raise ValueError(f"Participant IDs differ for question {question['id']}")
    if max(PARTICIPANT_COUNTS) > len(participant_ids):
        raise ValueError("The dataset has fewer participants than requested")
    random.Random(SAMPLING_SEED).shuffle(participant_ids)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model_kwargs = {"dtype": "auto"}
    if USE_INT8:
        model_kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_8bit=True, llm_int8_skip_modules=INT8_SKIP_MODULES
        )
    started_at = datetime.now()
    start = perf_counter()
    model = SentenceTransformer(MODEL_NAME, device=device, model_kwargs=model_kwargs)
    if device == "cuda":
        torch.cuda.synchronize()
    load_seconds = perf_counter() - start

    encode(model, [answers_by_question[0][pid] for pid in participant_ids[:BATCH_SIZE]])
    cpu_name = platform.processor() or platform.machine()
    cpu_info = Path("/proc/cpuinfo")
    if cpu_info.is_file():
        cpu_name = next(
            (line.split(":", 1)[1].strip() for line in cpu_info.read_text().splitlines()
             if line.startswith("model name")),
            cpu_name,
        )
    run_rows = []
    for count in PARTICIPANT_COUNTS:
        selected_ids = participant_ids[:count]
        samples = [[answers[pid] for pid in selected_ids] for answers in answers_by_question]
        for repeat in range(1, REPEATS + 1):
            print(f"{count} participants, repeat {repeat}/{REPEATS}", flush=True)
            if device == "cuda":
                torch.cuda.synchronize()
                torch.cuda.reset_peak_memory_stats()
            encoding_seconds = 0.0
            scoring_seconds = 0.0
            for answers in samples:
                start = perf_counter()
                embeddings = encode(model, answers)
                if device == "cuda":
                    torch.cuda.synchronize()
                encoding_seconds += perf_counter() - start

                start = perf_counter()
                embeddings = embeddings.astype("float32")
                scores = embeddings @ embeddings.T
                scoring_seconds += perf_counter() - start
                del scores, embeddings

            answer_count = count * len(samples)
            run_rows.append({
                "model": MODEL_NAME,
                "model_revision": model.model_card_data.base_model_revision,
                "quantization": "int8" if USE_INT8 else "None",
                "int8_skip_modules": ", ".join(INT8_SKIP_MODULES) if USE_INT8 else None,
                "batch_size": BATCH_SIZE,
                "dataset": DATASET_PATH.name,
                "sampling_seed": SAMPLING_SEED,
                "participant_count": count,
                "question_count": len(samples),
                "answer_count": answer_count,
                "repeat": repeat,
                "load_seconds": load_seconds,
                "encoding_seconds": encoding_seconds,
                "scoring_seconds": scoring_seconds,
                "answers_per_second": answer_count / encoding_seconds,
                "peak_allocated_gb": torch.cuda.max_memory_allocated() / 1e9 if device == "cuda" else None,
                "cpu_name": cpu_name,
                "gpu_name": torch.cuda.get_device_name() if device == "cuda" else None,
                "torch_version": str(torch.__version__),
                "torch_cuda": torch.version.cuda,
                "time": started_at,
            })

    output_path = RESULTS_DIR / f"benchmark_{started_at:%Y%m%d_%H%M%S_%f}.xlsx"
    write_results_to_excel(output_path, run_rows, {})
    print(output_path)


if __name__ == "__main__":
    main()
