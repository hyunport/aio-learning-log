"""W2-owned test doubles. No filesystem, network, shell or real clipboard I/O."""

import asyncio
from collections import defaultdict

from tman.contracts import (
    CommandSpan, CommandText, Completion, CompletionReply, Failure, ManBlock,
    ManDocument, QueryToken, Result, SourceInfo, TextUnit, TldrExample, TldrPage,
)


class FakeController:
    def __init__(self):
        self.generation = 0
        self.queries = []
        self.queues = defaultdict(asyncio.Queue)
        self.started = defaultdict(asyncio.Event)
        self.activated = []
        self.advanced = []
        self.retried = []
        self.closed_queries = []
        self.closed = False
        self.completion_handler = None

    def begin_query(self, command, goal="", *, mode="tui"):
        if not command or any(char in command for char in "/ ;"):
            return Result.failure(Failure("INVALID_COMMAND", "명령 이름을 확인해 주세요."))
        self.generation += 1
        token = QueryToken(self.generation, command, mode)
        self.queries.append((token, goal))
        return Result.success(token)

    async def events(self, token):
        self.started[token].set()
        while True:
            yield await self.queues[token].get()

    async def autocomplete(self, prefix, *, request_id):
        if self.completion_handler:
            return await self.completion_handler(prefix, request_id)
        matches = tuple(Completion(command) for command in ("docker", "docker-compose", "git", "tar")
                        if command.startswith(prefix))
        return CompletionReply(request_id, prefix, Result.success(matches))

    async def activate_man(self, token):
        self.activated.append(token)

    async def advance_man(self, token, *, last_visible_target):
        self.advanced.append((token, last_visible_target))

    async def retry_man(self, token, *, unit_ids):
        self.retried.append((token, unit_ids))

    async def close_query(self, token):
        self.closed_queries.append(token)

    async def aclose(self):
        self.closed = True


class FakeClipboard:
    def __init__(self, *, fail=False):
        self.fail = fail
        self.copied = []

    async def copy(self, text):
        self.copied.append(text)
        if self.fail:
            return Result.failure(Failure("COPY_FAILED", "복사에 실패했어요.", True))
        return Result.success()


def make_page(name="tar", *, language="en", count=4):
    document_id = f"tldr:{name}:{language}"
    examples = []
    for i in range(count):
        display = f"{name} -cvf archive{i}.tar path/to/directory"
        command = CommandText(
            raw=f"{name} -cvf {{{{archive{i}.tar}}}} {{{{path/to/directory}}}}",
            display=display, copy=display,
            spans=(CommandSpan(0, len(name), "command"),
                   CommandSpan(len(name) + 1, len(name) + 5, "option"),
                   CommandSpan(display.index("archive"), len(display), "placeholder")),
        )
        title = TextUnit(f"{document_id}:example:{i}:title", "tldr_example_title",
                         f"Create archive {i}", ())
        examples.append(TldrExample(f"{document_id}:example:{i}", title, command))
    description = TextUnit(f"{document_id}:description:0", "tldr_description",
                           "An archiving utility. [bold]literal[/bold]", ())
    return TldrPage(document_id, name, SourceInfo(language, "common", "https://example.org/tar"),
                    (description,), ("https://example.org/docs",), tuple(examples), "# raw source")


def make_man(name="tar", *, count=30, long=False):
    doc_id = f"man:{name}"
    blocks = [ManBlock(f"{doc_id}:heading", "heading", "DESCRIPTION", "DESCRIPTION", "",
                       "DESCRIPTION · 설명", None, None)]
    units = []
    for i in range(count):
        source = f"Paragraph {i}: " + ("A paragraph wraps across terminal rows. " * (4 if long else 1))
        unit = TextUnit(f"{doc_id}:paragraph:{i}", "man_prose", source, ())
        units.append(unit)
        blocks.append(ManBlock(unit.id, "paragraph", "DESCRIPTION", source, "  ", None, unit, i))
        if i % 4 == 3:
            blocks.append(ManBlock(f"{doc_id}:code:{i}", "code", "EXAMPLES", "tar -tf archive.tar",
                                   "    ", None, None, None))
    return ManDocument(doc_id, name, "raw man text", tuple(blocks), tuple(units))


async def ready(app, controller):
    token = app.active_token
    assert token is not None
    await asyncio.wait_for(controller.started[token].wait(), 2)
    return token
