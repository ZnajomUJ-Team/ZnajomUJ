from pathlib import Path
from itertools import combinations
from time import perf_counter
from datetime import datetime
import gc

from research.tools import load_questions
from research.tools import write_results_to_excel, write_analysis_workbook

EXPERIMENT_DIR = Path(__file__).resolve().parent
RESEARCH_DIR = EXPERIMENT_DIR.parents[1]
BATCH_SIZES = [8]
INT8_SKIP_MODULES = ["gate_proj", "up_proj", "down_proj"]
RESULTS_DIR = EXPERIMENT_DIR / "results"
MODEL_NAME = "Qwen/Qwen3-Embedding-"
SIZES = ["0.6B", "4B", "8B"]
SELECTED_MODEL = "Qwen3-Embedding-8B"
DATASET_IDs = ["informal_style_v1", "interests_v1", "preferences_v1", "preferences_check_v1"]

PROMPT = (
    "Instruct: Represent what the respondent wants, avoids, or considers "
    "important in this Polish survey response. Preserve negation, "
    "priorities, and the respondent's role.\nQuery: "
)

if __name__ == "__main__":
    for DATASET_ID in DATASET_IDs:
        DATASET_PATH = RESEARCH_DIR / "data" / DATASET_ID.__add__(".json")
        questions, errors = load_questions(DATASET_PATH)    # proper error handling should be added at some point
        if errors:
            raise errors[0]
        
        
        from sentence_transformers import SentenceTransformer
        from transformers import BitsAndBytesConfig
        import torch
        
        device = "cuda" if torch.cuda.is_available() else "cpu"
        for BATCH_SIZE in BATCH_SIZES:
            OUTPUT_FILE_NAME = f"{DATASET_ID}_prompt_v2_w_newline.xlsx"
            rows_by_sheet = {}
            run_rows = []
            
            for SIZE in SIZES:
                if device == "cuda":
                    torch.cuda.reset_peak_memory_stats()
                    
                model_kwargs={"dtype": "auto"}
                if SIZE == "8B":  # Mixed INT8 precision keeps the 8B model within 16 GB of VRAM.
                    model_kwargs["quantization_config"] = BitsAndBytesConfig(
                                                            load_in_8bit=True,
                                                            llm_int8_skip_modules=INT8_SKIP_MODULES
                                                        )
                    
                model = SentenceTransformer(
                    model_name_or_path=MODEL_NAME + SIZE,
                    device=device,
                    model_kwargs=model_kwargs,
                )
                
                
                rows = []
                encoding_seconds = 0.0
                expected_rankings = {}
                for question in questions:
                    if "expected_rankings" in question:
                        expected_rankings[question['id']] = question['expected_rankings'] 
                        
                    answers = question['answers']
                    
                    # Encode each answer without the survey question.
                    start = perf_counter()
                    embeddings = model.encode(
                        [answer['text'] for answer in answers],
                        prompt=PROMPT,
                        normalize_embeddings=True,
                        convert_to_numpy=True,
                        batch_size=BATCH_SIZE,
                    )
                    encoding_seconds += perf_counter() - start
                    
                    
                    embeddings = embeddings.astype("float32")
                    scores = embeddings @ embeddings.T
                    for i, j in combinations(range(len(answers)), 2):
                        score = float(scores[i, j])
                        rows.append(
                            {
                                "question_id"       : question["id"],
                                "answer_a_id"       : answers[i]["id"],
                                "answer_b_id"       : answers[j]["id"],
                                "cosine_similarity" : score,
                                "question"          : question['text'],
                                "answer_a"          : answers[i]["text"],
                                "answer_b"          : answers[j]["text"],
                            }               
                        )
                        
                rows_by_sheet[f"Qwen3-Embedding-{SIZE}"] = rows
                run_rows.append({
                    "model"             : MODEL_NAME + SIZE,
                    "model_revision"    : model.model_card_data.base_model_revision,
                    "quantization"      : "int8" if SIZE == "8B" else "None",
                    "int8_skip_modules" : ", ".join(INT8_SKIP_MODULES) if SIZE == "8B" else None,
                    "batch_size"        : BATCH_SIZE,
                    "input_format"      : "answers only",
                    "encoding_seconds"  : encoding_seconds,
                    "peak_allocated_gb" : torch.cuda.max_memory_allocated() / (1000**3) if device == "cuda" else None,
                    "dataset"           : DATASET_PATH.name,
                    "prompt"            : PROMPT,
                    "torch_cuda"        : torch.version.cuda,
                    "pair_count"        : len(rows),
                    "time"              : datetime.now()
                })
                del model
                gc.collect()

            # write_results_to_excel(
            #     RESULTS_DIR / OUTPUT_FILE_NAME.__add__(f"{BATCH_SIZE}.xlsx"),
            #     run_rows, 
            #     rows_by_sheet, 
            # )
            output_path = RESULTS_DIR / OUTPUT_FILE_NAME
            write_analysis_workbook(
                output_path,
                run_rows, 
                rows_by_sheet, 
                expected_rankings=expected_rankings,
                selected_model=SELECTED_MODEL
            )
            print(output_path)
