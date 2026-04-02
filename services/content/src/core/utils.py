from typing import List


def build_comment_tree(comments: list) -> list:
    comment_map = {}
    for c in comments:
        c_dict = c if isinstance(c, dict) else c.__dict__.copy()
        c_dict.setdefault("replies", [])
        comment_map[str(c_dict["id"])] = c_dict

    roots = []
    for c_dict in comment_map.values():
        parent_id = c_dict.get("parent_id")
        if parent_id and str(parent_id) in comment_map:
            comment_map[str(parent_id)]["replies"].append(c_dict)
        else:
            roots.append(c_dict)
    return roots
