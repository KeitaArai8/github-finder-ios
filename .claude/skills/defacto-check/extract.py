#!/usr/bin/env python3
"""標準入力の文書から、キーワードを含む項目を 1 行に 1 件ずつ出力する。

使い方: curl ... | python3 extract.py <キーワード>...

Apple のドキュメント (JSON)、Atom フィード、テキスト (Markdown など) を読む。
Apple のドキュメントでは、項目の上にある見出しも照合の対象にし、出力に含める。
リリースノートの一覧のように、ほかのページへのリンクが並ぶときは、題名とパスを 1 件とする。
"""

import json
import sys
import xml.etree.ElementTree as ET

ATOM = "{http://www.w3.org/2005/Atom}"


def plain_text(node):
    if isinstance(node, list):
        return "".join(plain_text(child) for child in node)
    if node.get("type") == "text":
        return node["text"]
    if node.get("type") == "codeVoice":
        return node["code"]
    if node.get("type") == "codeListing":
        return " ".join(node["code"])
    if node.get("type") == "reference":
        return node.get("overridingTitle") or node["identifier"].split("/")[-1]
    return " ".join(
        plain_text(node[key]) for key in ("inlineContent", "content", "items") if key in node
    )


def apple_doc_items(source):
    page = json.loads(source)
    headings = {}
    for section in page["primaryContentSections"]:
        for block in section.get("content", []):
            if block["type"] == "heading":
                level = block["level"]
                headings = {k: v for k, v in headings.items() if k < level}
                headings[level] = block["text"]
                continue
            for item in block.get("items", [block]):
                yield " / ".join([*headings.values(), plain_text(item)])
    for topic in page.get("topicSections", []):
        for identifier in topic["identifiers"]:
            link = page["references"][identifier]
            yield f'{link["title"]} / {link["url"]}'


def atom_items(source):
    for entry in ET.fromstring(source).iter(ATOM + "entry"):
        yield f'{entry.findtext(ATOM + "title")} / {entry.find(ATOM + "link").get("href")}'


def main():
    source = sys.stdin.read().strip()
    keywords = [keyword.lower() for keyword in sys.argv[1:]]
    if source.startswith("{"):
        items = apple_doc_items(source)
    elif source.startswith("<?xml"):
        items = atom_items(source)
    else:
        items = source.splitlines()

    items = [" ".join(item.split()) for item in items]
    matches = [item for item in items if any(keyword in item.lower() for keyword in keywords)]
    if not matches:
        sys.exit("一致する項目が 1 件もない。取得に失敗したか、ページの形式が変わっている")
    print(*matches, sep="\n")


main()
