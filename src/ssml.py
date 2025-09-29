#!/usr/bin/env python3
"""
SSML (Speech Synthesis Markup Language) is a subset of XML specifically
designed for controlling synthesis. You can see examples of how the SSML
should be parsed in the unit tests below.
"""

#
# DO NOT USE CHATGPT, COPILOT, OR ANY AI CODING ASSISTANTS.
# Conventional auto-complete and Intellisense are allowed.
#
# DO NOT USE ANY PRE-EXISTING XML PARSERS FOR THIS TASK - lxml, ElementTree, etc.
# You may use online references to understand the SSML specification, but DO NOT read
# online references for implementing an XML/SSML parser.
#

from dataclasses import dataclass
from typing import List, Union, Dict

SSMLNode = Union["SSMLText", "SSMLTag"]


@dataclass
class SSMLTag:
    name: str
    attributes: dict[str, str]
    children: list[SSMLNode]

    def __init__(
        self, name: str, attributes: Dict[str, str] = {}, children: List[SSMLNode] = []
    ):
        self.name = name
        self.attributes = attributes
        self.children = children


@dataclass
class SSMLText:
    text: str

    def __init__(self, text: str):
        self.text = text


def parseSSML(ssml: str) -> SSMLNode:
    s = ssml.strip()
    if not s.startswith("<") or "</" not in s:
        raise Exception("Invalid SSML")

    n = len(s)

    def consume_ws(pos: int) -> int:
        while pos < n and s[pos].isspace():
            pos += 1
        return pos

    def read_name(pos: int) -> (str, int):
        start = pos
        if pos < n and s[pos].isalpha():
            pos += 1
            # allow -, _, ., : in names (for attributes like baz:foo)
            while pos < n and (s[pos].isalnum() or s[pos] in ["-", "_", ".", ":"]):
                pos += 1
        else:
            raise Exception("Invalid tag name")
        return s[start:pos], pos

    def read_until_lt(pos: int) -> tuple[str, int]:
        start = pos
        while pos < n and s[pos] != "<":
            pos += 1
        return s[start:pos], pos

    def parse_attributes(pos: int) -> tuple[Dict[str, str], int]:
        attrs: Dict[str, str] = {}
        pos = consume_ws(pos)
        while pos < n and s[pos] not in [">", "/"]:
            key, pos = read_name(pos)
            pos = consume_ws(pos)
            if pos >= n or s[pos] != "=":
                raise Exception("Invalid attribute (missing '=')")
            pos += 1  # skip '='
            pos = consume_ws(pos)
            if pos >= n or s[pos] != '"':
                raise Exception("Attribute value must use double quotes")
            pos += 1  # skip opening quote
            val_start = pos
            while pos < n and s[pos] != '"':
                pos += 1
            if pos >= n:
                raise Exception("Unterminated attribute value")
            val = s[val_start:pos]
            attrs[key] = val
            pos += 1  # skip closing quote
            pos = consume_ws(pos)
        return attrs, pos

    def parse_node(pos: int) -> tuple[SSMLNode, int]:
        # Text node
        if pos >= n or s[pos] != "<":
            text, pos = read_until_lt(pos)
            return SSMLText(unescapeXMLChars(text)), pos

        # Opening "<"
        pos += 1
        pos = consume_ws(pos)

        # No bare closing tags here
        if pos < n and s[pos] == "/":
            raise Exception("Unexpected closing tag")

        name, pos = read_name(pos)
        attrs, pos = parse_attributes(pos)
        pos = consume_ws(pos)

        # Self-closing <tag .../>
        if pos < n and s[pos] == "/":
            if pos + 1 >= n or s[pos + 1] != ">":
                raise Exception("Invalid self-closing tag")
            pos += 2
            return SSMLTag(name=name, attributes=attrs, children=[]), pos

        if pos >= n or s[pos] != ">":
            raise Exception("Expected '>'")
        pos += 1  # consume '>'

        # Parse children until closing tag
        children: List[SSMLNode] = []
        while True:
            if pos < n and s[pos : pos + 2] == "</":
                pos += 2
                pos = consume_ws(pos)  # allow spaces after </
                close_name, pos = read_name(pos)
                if close_name != name:
                    raise Exception("Mismatched closing tag")
                pos = consume_ws(pos)
                if pos >= n or s[pos] != ">":
                    raise Exception("Expected '>' at close")
                pos += 1
                break
            elif pos < n and s[pos] == "<":
                child, pos = parse_node(pos)
                children.append(child)
            else:
                text, pos = read_until_lt(pos)
                if text != "":
                    children.append(SSMLText(unescapeXMLChars(text)))

        return SSMLTag(name=name, attributes=attrs, children=children), pos

    root, i = parse_node(0)
    i = consume_ws(i)
    if i != n:
        raise Exception("Extra content after root element")
    if not isinstance(root, SSMLTag) or root.name != "speak":
        raise Exception("Root element must be <speak>")
    return root


def ssmlNodeToText(node: SSMLNode) -> str:
    if isinstance(node, SSMLText):
        return node.text
    if isinstance(node, SSMLTag):
        attrs = ""
        if node.attributes:
            attrs = " " + " ".join(f'{k}="{v}"' for k, v in node.attributes.items())
        inner = "".join(ssmlNodeToText(c) for c in node.children)
        return f"<{node.name}{attrs}>{inner}</{node.name}>"
    raise Exception("Unknown node type")


def unescapeXMLChars(text: str) -> str:
    # unescape in order that doesn't over-decode
    return text.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


def escapeXMLChars(text: str) -> str:
    # escape; order prevents double-escaping
    return text.replace("<", "&lt;").replace(">", "&gt;").replace("&", "&amp;")

# Example usage:
# ssml_string = '<speak>Hello, <break time="500ms"/>world!</speak>'
# parsed_ssml = parseSSML(ssml_string)
# text = ssmlNodeToText(parsed_ssml)
# print(text)