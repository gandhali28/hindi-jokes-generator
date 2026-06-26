from typing import List, TypedDict


class SearchDoc(TypedDict):
    title: str
    url: str


class Candidate(TypedDict):
    candidate_id: str
    doc_id: str
    text: str
    char_len: int


class StageOutput(TypedDict, total=False):
    model: str
    created_at_utc: str
    input_file: str
    total_input_jokes: int
    accepted_count: int
    rejected_count: int
    generated_count: int
    corrected_count: int
    jokes: List[dict]
    generated: List[dict]
    corrected_jokes: List[dict]
    accepted: List[dict]
    rejected: List[dict]

