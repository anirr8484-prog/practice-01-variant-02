from time import time
from typing import NamedTuple


class Entity(NamedTuple):
    id: int
    created: int
    ip: str
    locale: str
    platform: str


class Instruction(NamedTuple):
    id: int
    created: int
    argument: str
    entity: int
    description: str
    tags: str
    stage: str
    launched: int


class Reply(NamedTuple):
    id: int
    created: int
    response: str
    stage: str
    error: str
    instruction: int
    cache_hit: int


REPORT_WINDOW = 8 * 60
OPERATIONS = (
    "create_entity", "list_entities", "get_entity",
    "create_instruction", "list_instructions", "get_instruction",
    "create_reply", "list_replies", "get_reply", "report",
)


def project_report(entities, instructions, now):
    """Project distinct locale/tag pairs after filtering the outer join."""
    tags = {}
    for row in instructions:
        tags.setdefault(row["entity"], set()).add(row["tags"])
    return [
        {"locale": locale, "tags": tag}
        for locale, tag in dict.fromkeys(
            (row["locale"], tag)
            for row in entities
            if row["created"] >= now - REPORT_WINDOW
            for tag in sorted(tags.get(row["id"], ())) or (None,)
        )
    ]


def lookup(records, identifier):
    for record in records:
        if record.id == identifier:
            return record._asdict()
    raise KeyError(f"Unknown id {identifier}")


def append(records, schema, fields):
    parameters = dict(fields)
    parameters.setdefault("created", int(time()))
    row = schema(**parameters)
    for name, kind in schema.__annotations__.items():
        if type(getattr(row, name)) is not kind:
            raise ValueError(f"{name} must be {kind.__name__}")
    if any(record.id == row.id for record in records):
        raise ValueError(f"Duplicate id {row.id}")
    records.append(row)
    return row._asdict()


class Model:
    def __init__(self):
        self.entities = []
        self.instructions = []
        self.replies = []

    def create_entity(self, fields):
        return append(self.entities, Entity, fields)

    def list_entities(self):
        return [row._asdict() for row in self.entities]

    def get_entity(self, identifier):
        return lookup(self.entities, identifier)

    def create_instruction(self, fields):
        self.get_entity(fields["entity"])
        return append(self.instructions, Instruction, fields)

    def list_instructions(self):
        return [row._asdict() for row in self.instructions]

    def get_instruction(self, identifier):
        return lookup(self.instructions, identifier)

    def create_reply(self, fields):
        self.get_instruction(fields["instruction"])
        return append(self.replies, Reply, fields)

    def list_replies(self):
        return [row._asdict() for row in self.replies]

    def get_reply(self, identifier):
        return lookup(self.replies, identifier)

    def report(self):
        return project_report(
            self.list_entities(), self.list_instructions(), int(time())
        )
