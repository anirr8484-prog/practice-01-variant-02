import logging
from socket import create_connection
from socketserver import BaseRequestHandler, TCPServer
from xmlrpc.client import dumps, loads

from src.model import Model, OPERATIONS

HOST = "127.0.0.1"
PORT = 9011
REQUEST_LENGTH = 5
RESPONSE_LENGTH = 4
OPERATION_LENGTH = 1
BYTE_ORDER = "little"
MAX_BODY = 1024 * 1024
TIMEOUT = 5
CODE_BY_NAME = {name: opcode for opcode, name in enumerate(OPERATIONS, 1)}
NAME_BY_CODE = {opcode: name for name, opcode in CODE_BY_NAME.items()}
LOGGER = logging.getLogger(__name__)


def read_exact(connection, size):
    data = bytearray()
    while len(data) < size:
        chunk = connection.recv(size - len(data))
        if not chunk:
            raise EOFError("Incomplete RPC frame")
        data.extend(chunk)
    return bytes(data)


def read_number(connection, width):
    return int.from_bytes(read_exact(connection, width), BYTE_ORDER)


def read_body(connection, size):
    if size > MAX_BODY:
        raise ValueError("RPC payload is too large")
    body = read_exact(connection, size)
    if b"<!DOCTYPE" in body.upper():
        raise ValueError("DTD is forbidden")
    return loads(body)[0]


def encode(*values):
    return dumps(values, allow_none=True, encoding="utf-8").encode("utf-8")


class Handler(BaseRequestHandler):
    def handle(self):
        connection = self.request
        connection.settimeout(TIMEOUT)
        try:
            opcode = read_number(connection, OPERATION_LENGTH)
        except (EOFError, OSError):
            return
        response = self.dispatch(connection, opcode)
        payload = encode(response)
        if len(payload) > MAX_BODY:
            response = {"error": "RPC response is too large"}
            payload = encode(response)
        LOGGER.info("operation=%s response=%r", opcode, response)
        connection.sendall(
            len(payload).to_bytes(RESPONSE_LENGTH, BYTE_ORDER)
            + bytes((opcode,)) + payload
        )

    def dispatch(self, connection, opcode):
        try:
            size = read_number(connection, REQUEST_LENGTH)
            arguments = read_body(connection, size)
            operation = getattr(self.server.model, NAME_BY_CODE[opcode])
            return {"result": operation(*arguments)}
        except Exception as error:
            return {"error": str(error)}


class Server(TCPServer):
    allow_reuse_address = True

    def __init__(self, address=(HOST, PORT)):
        super().__init__(address, Handler)
        self.model = Model()


class RemoteError(Exception):
    """An RPC operation failed on the server."""


class Client:
    def __init__(self, address=(HOST, PORT)):
        self.address = address

    def call(self, operation, *arguments):
        opcode = CODE_BY_NAME[operation]
        body = encode(*arguments)
        if len(body) > MAX_BODY:
            raise ValueError("RPC payload is too large")
        with create_connection(self.address, timeout=TIMEOUT) as connection:
            connection.sendall(
                bytes((opcode,)) + len(body).to_bytes(REQUEST_LENGTH, BYTE_ORDER)
                + body
            )
            size = read_number(connection, RESPONSE_LENGTH)
            if read_number(connection, OPERATION_LENGTH) != opcode:
                raise RemoteError("RPC response operation does not match")
            response, = read_body(connection, size)
        if "error" in response:
            raise RemoteError(response["error"])
        return response["result"]

    def create_entity(self, fields):
        return self.call("create_entity", fields)

    def list_entities(self):
        return self.call("list_entities")

    def get_entity(self, identifier):
        return self.call("get_entity", identifier)

    def create_instruction(self, fields):
        return self.call("create_instruction", fields)

    def list_instructions(self):
        return self.call("list_instructions")

    def get_instruction(self, identifier):
        return self.call("get_instruction", identifier)

    def create_reply(self, fields):
        return self.call("create_reply", fields)

    def list_replies(self):
        return self.call("list_replies")

    def get_reply(self, identifier):
        return self.call("get_reply", identifier)

    def report(self):
        return self.call("report")
