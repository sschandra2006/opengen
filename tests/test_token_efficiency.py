"""Task 6: Native JSON schema decoding, /no_think, Chain of Draft, TOON inputs, L1 Motion DSL."""
import json

from pydantic import BaseModel

from opengen.domain.dense_dsl import (
    decode_toon_table,
    encode_toon_table,
    parse_motion_l1_dsl,
)
from opengen.providers.constrained import (
    build_chain_of_draft_instruction,
    build_constrained_decode_kwargs,
    maybe_apply_no_think,
)


class _SampleOut(BaseModel):
    title: str
    count: int


def test_constrained_decode_kwargs_passes_json_schema():
    ollama_kw = build_constrained_decode_kwargs("ollama/qwen3:4b", _SampleOut)
    assert ollama_kw["format"] == _SampleOut.model_json_schema()

    openai_kw = build_constrained_decode_kwargs("openai/gpt-4o-mini", _SampleOut)
    assert openai_kw["response_format"]["type"] == "json_schema"
    assert openai_kw["response_format"]["json_schema"]["schema"] == _SampleOut.model_json_schema()


def test_qwen3_no_think_and_chain_of_draft():
    assert maybe_apply_no_think("ollama/qwen3:4b", "Extract fields", structured=True).startswith("/no_think")
    assert not maybe_apply_no_think("ollama/qwen3:4b", "Deep essay", structured=False).startswith("/no_think")
    assert not maybe_apply_no_think("ollama/llama3.2:3b", "Extract fields", structured=True).startswith("/no_think")

    cod = build_chain_of_draft_instruction(max_words_per_step=5)
    assert "5 words" in cod


def test_toon_table_shrinks_and_roundtrips():
    rows = [
        {"sku": f"SKU{i:03d}", "name": f"Product {i}", "category": "Beverage", "price": 100 + i, "stock": 50 + i}
        for i in range(25)
    ]
    indented_json = json.dumps(rows, indent=2)
    toon = encode_toon_table(rows, table_name="items")
    assert len(toon) <= len(indented_json) * 0.70, f"TOON ({len(toon)}) did not save >=30% vs JSON ({len(indented_json)})"
    decoded = decode_toon_table(toon)
    assert len(decoded) == len(rows)
    assert decoded[0]["sku"] == "SKU000"
    assert str(decoded[-1]["price"]) == "124"


def test_parse_motion_l1_dsl_expands_to_l2_scenes():
    dsl = """
    hook | 0-2.5 | Stop wasting hours on slides | punch_in
    proof | 2.5-7.0 | OpenGen compiles decks in 2s | slide_up
    metric | 7.0-11.0 | 82% fewer LLM tokens | counter
    cta | 11.0-15.0 | Try opengen init today | fade
    """
    scenes = parse_motion_l1_dsl(dsl)
    assert len(scenes) == 4
    assert scenes[0]["role"] == "hook"
    assert scenes[0]["start"] == 0.0
    assert scenes[0]["end"] == 2.5
    assert scenes[0]["duration"] == 2.5
    assert scenes[0]["text"] == "Stop wasting hours on slides"
    assert scenes[0]["motion"] == "punch_in"
    assert scenes[3]["end"] == 15.0
