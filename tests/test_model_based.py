from threading import Thread
from time import time
import unittest

from hypothesis import settings, strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule

from src.rpc import Client, RemoteError, Server

IDS = st.integers(1, 5)
LABELS = st.sampled_from(["ru", "en", "test"])
NOW = int(time())
PAST = NOW - 600


class ModelBasedRPC(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        self.server = Server(("127.0.0.1", 0))
        self.thread = Thread(target=self.server.serve_forever, args=(0.005,))
        self.thread.start()
        self.client = Client(self.server.server_address)
        self.entities = {}
        self.instructions = {}
        self.replies = {}

    def teardown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()

    def compare_create(self, create, records, row, reference_exists=True):
        if row["id"] in records or not reference_exists:
            with unittest.TestCase().assertRaises(RemoteError):
                create(row)
        else:
            assert create(row) == row
            records[row["id"]] = row

    @rule(identifier=IDS, fresh=st.booleans(), locale=LABELS)
    def create_entity(self, identifier, fresh, locale):
        row = dict(id=identifier, created=NOW if fresh else PAST,
                   ip="::1", locale=locale, platform="macOS")
        self.compare_create(self.client.create_entity, self.entities, row)

    @rule(identifier=IDS, entity=IDS, tags=LABELS)
    def create_instruction(self, identifier, entity, tags):
        row = dict(id=identifier, entity=entity, tags=tags, created=NOW,
                   argument="{}", description="", stage="idle", launched=0)
        self.compare_create(
            self.client.create_instruction, self.instructions, row,
            entity in self.entities,
        )

    @rule(identifier=IDS, instruction=IDS)
    def create_reply(self, identifier, instruction):
        row = dict(id=identifier, instruction=instruction, created=NOW,
                   response="{}", error="", stage="done", cache_hit=0)
        self.compare_create(
            self.client.create_reply, self.replies, row,
            instruction in self.instructions,
        )

    @rule(identifier=IDS)
    def lookups(self, identifier):
        for getter, records in (
            (self.client.get_entity, self.entities),
            (self.client.get_instruction, self.instructions),
            (self.client.get_reply, self.replies),
        ):
            if identifier in records:
                assert getter(identifier) == records[identifier]
            else:
                with unittest.TestCase().assertRaises(RemoteError):
                    getter(identifier)

    @invariant()
    def compare_state(self):
        assert self.client.list_entities() == list(self.entities.values())
        assert self.client.list_instructions() == list(
            self.instructions.values()
        )
        assert self.client.list_replies() == list(self.replies.values())
        expected = set()
        for row in self.entities.values():
            if row["created"] == NOW:
                matches = [
                    value["tags"] for value in self.instructions.values()
                    if value["entity"] == row["id"]
                ]
                tags = matches or [None]
                expected.update((row["locale"], tag) for tag in tags)
        report = self.client.report()
        assert len(report) == len(expected)
        assert {(row["locale"], row["tags"]) for row in report} == expected


TestRPC = ModelBasedRPC.TestCase
TestRPC.settings = settings(
    max_examples=45, stateful_step_count=24, deadline=None,
)
