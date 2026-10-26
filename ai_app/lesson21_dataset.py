from pathlib import Path
from typing import Literal

from pydantic import BaseModel,ConfigDict,Field

class EvalCase(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True
    )
    case_id: str = Field(min_length=1)
    category: Literal[
        "normal",
        "boundary",
        "ambiguous",
        "out_of_scope",
        "format",
        "nonexistent"
    ]
    question: str = Field(min_length=1)
    expected_checks: list[str] = Field(min_length=1)

class EvalDataset(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True
    )
    version: str = Field(min_length=1)
    cases: list[EvalCase] = Field(min_length=1)

def load_dataset():
    dataset_file = (
        Path(__file__).resolve().parent / "evals" / "python_cases.json"
    )

    raw_text = dataset_file.read_text(encoding="utf-8")
    dataset = EvalDataset.model_validate_json(raw_text)

    seen_ids = []

    for case in dataset.cases:
        if case.case_id in seen_ids:
            raise ValueError(f"案例编号重复：{case.case_id}")

        seen_ids.append(case.case_id)

        for check in case.expected_checks:
            if check.strip() == "":
                raise ValueError(f"{case.case_id}存在空白检查点。")

    return dataset

def main():
    try:
        dataset = load_dataset()
    except (OSError,ValueError) as error:
        print("评测集检查失败：")
        print(error)
        return

    print("评测集检查通过。")
    print("版本：",dataset.version)
    print("案例数量：",len(dataset.cases))

    for case in dataset.cases:
        print(f"-{case.case_id} | {case.category} | \n{len(case.expected_checks)} 个检查点")
        print("  问题：",case.question)

if __name__ == "__main__":
    main()
