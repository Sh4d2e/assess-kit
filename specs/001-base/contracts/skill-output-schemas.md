# Skill Output Validation Schemas

Per constitution Principle II (Deterministic Execution Around Probabilistic
Output), every skill MUST validate LLM-generated output against the schema
below *before* calling the corresponding script. A skill that receives output
failing validation MUST re-prompt the LLM or surface an error to the user —
it MUST NOT call the script with unvalidated data. This is the concrete
mechanism referenced by the plan's Constitution Check for Principle II.

## assess-define

Required LLM output shape before calling `assess-define`:

```json
{"frameworks": ["string", "..."], "open_questions": ["string", "..."]}
```

`frameworks` and `open_questions` MUST both be arrays (possibly empty) of
strings; any other shape (missing keys, wrong types) is rejected by the skill
before persistence.

## assess-review

Required shape for the element list before calling `assess-review`:

```json
{"elements": [{"name": "string", "description": "string", "source": "definition|diagram:<diagram_id>"}]}
```

`elements` MUST be an array; each entry MUST have non-empty `name` and
`description` strings and a `source` value that is either the literal
`"definition"` or `"diagram:<diagram_id>"` referencing a diagram already
present in `diagrams/index.json` (per data-model.md §Element).

## assess-stride

Required shape before calling `assess-stride`:

```json
{"findings": [{"element_id": "string", "stride_category": "Spoofing|Tampering|Repudiation|Information Disclosure|Denial of Service|Elevation of Privilege", "potential_risk": "string"}]}
```

`element_id` MUST match an existing entry in `elements.md`; `stride_category`
MUST be one of the six enumerated STRIDE values — any other value is
rejected by the skill before persistence.

## assess-constitution

Required shape before calling `assess-constitution`:

```json
{"principles_markdown": "string"}
```

`principles_markdown` MUST be non-empty. The skill is responsible for
ensuring the content is well-formed Markdown before it is written to
`constitution.md`; the script itself performs no Markdown validation.

## assess-diagram

No LLM-shaped output requires validation — diagram files are stored as
submitted (Research Item 4: image/text content is not interpreted by the
deterministic layer), so this skill calls `assess-diagram` directly with the
user-submitted file path.
