from pathlib import Path
import pandas as pd
from openpyxl.styles import PatternFill


def write_results_to_excel(output_path: str | Path, run_rows: list[dict], rows_by_name: dict[str, list]) -> None:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output_path) as writer:
        df = pd.DataFrame(run_rows)
        df.to_excel(writer, sheet_name='run', index=False)
        for model_name, rows in rows_by_name.items():
            df = pd.DataFrame(rows)
            df.to_excel(writer, sheet_name=model_name, index=False)
   
   
def write_analysis_workbook(
    output_path: str | Path, 
    run_rows: list[dict], 
    rows_by_name: dict[str, list], 
    expected_rankings: dict[str, list],
    selected_model: str,
    k: int = 3
) -> None:

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        # run
        pd.DataFrame(run_rows).to_excel(writer, sheet_name='run', index=False)
        
        # expected_rankings
        er_rows = []
        for question_id, rankings in expected_rankings.items():
            for ranking in rankings:
                er_row = {
                    'question_id': question_id,
                    **ranking
                }
                for model_name, rows in rows_by_name.items():
                    for row in rows:
                        if row['question_id'] != question_id:
                            continue
                        
                        er_row['question'] = row['question']
                        pair = {row['answer_a_id'], row['answer_b_id']}
                        
                        anchor_is_a = ranking['anchor'] == row['answer_a_id']
                        
                        if pair == {ranking["anchor"], ranking["higher"]}:
                            er_row["anchor_answer"] = row["answer_a"] if anchor_is_a else row["answer_b"]
                            er_row["higher_answer"] = row["answer_b"] if anchor_is_a else row["answer_a"]
                            er_row[f"higher - {model_name}"] = row["cosine_similarity"]
                            
                        elif pair == {ranking["anchor"], ranking["lower"]}:
                            er_row["lower_answer"] = row["answer_b"] if anchor_is_a else row["answer_a"]
                            er_row[f"lower - {model_name}"] = row["cosine_similarity"]
                
                    er_row[f"difference - {model_name}"] = er_row[f"higher - {model_name}"] - er_row[f"lower - {model_name}"]
                    
                
                er_rows.append(er_row)
        
        if er_rows:          
            df = pd.DataFrame(er_rows)
            df.insert(1, "question", df.pop("question"))
            df.insert(3, "anchor_answer", df.pop("anchor_answer"))
            df.insert(5, "higher_answer", df.pop("higher_answer"))   
            df.insert(7, "lower_answer", df.pop("lower_answer"))
            score_columns = [
                f"{metric} - {model_name}"
                for model_name in rows_by_name
                for metric in ("higher", "lower", "difference")
            ]
            ranking_columns = [column for column in df.columns if column not in score_columns]
            df.to_excel(writer, sheet_name="expected_rankings", columns=ranking_columns + score_columns, index=False)

            sheet = writer.sheets["expected_rankings"]
            positive_fill = PatternFill(fill_type="solid", fgColor="FFC6EFCE")
            negative_fill = PatternFill(fill_type="solid", fgColor="FFFFC7CE")
            for header in sheet[1]:
                if not header.value.startswith("difference - "):
                    continue

                for cell in sheet[header.column_letter][1:]:
                    if cell.value in (None, "", 0):
                        continue

                    cell.fill = positive_fill if cell.value > 0 else negative_fill
        
        # k_nearest
        neighbors_by_answer = {}

        for row in rows_by_name[selected_model]:
            for source, target in [("a", "b"), ("b", "a")]:
                anchor_id = row[f"answer_{source}_id"]
                key = (row["question_id"], anchor_id)

                if key not in neighbors_by_answer:
                    neighbors_by_answer[key] = []

                neighbors_by_answer[key].append({
                    "model": selected_model,
                    "question_id": row["question_id"],
                    "question": row["question"],
                    "anchor_id": anchor_id,
                    "anchor_answer": row[f"answer_{source}"],
                    "neighbor_id": row[f"answer_{target}_id"],
                    "neighbor_answer": row[f"answer_{target}"],
                    "cosine_similarity": row["cosine_similarity"],
                })

        nearest_rows = []
        for neighbors in neighbors_by_answer.values():
            neighbors.sort(key=lambda row: row["cosine_similarity"], reverse=True)
            for rank, neighbor in enumerate(neighbors[:k], start=1):
                nearest_rows.append({"rank": rank, **neighbor})

        pd.DataFrame(nearest_rows).to_excel(writer, sheet_name="k_nearest", index=False)
        
        # matrix
        sheet = writer.book.create_sheet("matrix")
        sheet.column_dimensions["B"].width = 55
        sheet.freeze_panes = "C3"

        ids_by_question = {}
        for question_id, answer_id in neighbors_by_answer:
            ids_by_question.setdefault(question_id, []).append(answer_id)

        for question_id, answer_ids in ids_by_question.items():
            first = neighbors_by_answer[(question_id, answer_ids[0])][0]
            sheet.append([question_id, first["question"], selected_model])
            sheet.append(["answer_id", "answer", *answer_ids])
            first_data_row = sheet.max_row + 1

            for answer_id in answer_ids:
                neighbors = neighbors_by_answer[(question_id, answer_id)]
                scores = {n["neighbor_id"]: n["cosine_similarity"] for n in neighbors}
                sheet.append([
                    answer_id,
                    neighbors[0]["anchor_answer"],
                    *[scores.get(other_id) for other_id in answer_ids],
                ])

            for row in sheet.iter_rows(
                min_row=first_data_row,
                max_row=sheet.max_row,
                min_col=3,
                max_col=2 + len(answer_ids),
            ):
                for cell in row:
                    if cell.value is None:
                        continue

                    score = cell.value
                    strength = min(abs(score), 1.0)
                    target = (45, 145, 80) if score >= 0 else (200, 65, 65)
                    rgb = [round(255 + (channel - 255) * strength) for channel in target]
                    color = "FF" + "".join(f"{channel:02X}" for channel in rgb)

                    cell.fill = PatternFill(fill_type="solid", fgColor=color)
            sheet.append([])        
                
                
                
                
