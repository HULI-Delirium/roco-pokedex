"""有向进化森林。只沿可见、同族的真实边递归，独立起点分别编号。"""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from .analysis import DETAILS, TYPE_JOINS, SessionDep, Specimen, SpriteId, specimen

router = APIRouter(prefix="/api", tags=["进化研究"])


class TreeNode(Specimen):
    root_id: int
    depth: int
    parent_id: int | None
    condition: str | None


class FamilyTree(BaseModel):
    family_id: int
    current_root: int
    roots: list[int]
    nodes: list[TreeNode]


class PathResult(BaseModel):
    reachable: bool
    reason: str
    steps: int | None
    nodes: list[TreeNode]


# 33 个十位整数及分隔符最多占 364 字符。非树输入在递归前排除多父边。
FOREST = """
WITH RECURSIVE members AS (
    SELECT id,family_id FROM sprite
    WHERE family_id=(SELECT family_id FROM sprite WHERE id=:start AND implemented=1)
    AND implemented=1
), parents AS (
    SELECT m.id,COUNT(a.id) AS n,MIN(a.id) AS parent_id,
        MAX(a.family_id<>m.family_id) AS outside_family
    FROM members m
    LEFT JOIN evolution e ON e.to_sprite_id=m.id
    LEFT JOIN sprite a ON a.id=e.from_sprite_id AND a.implemented=1
    GROUP BY m.id
), tree(id,root_id,depth,trail) AS (
    SELECT id,id,0,CAST(CONCAT('/',id,'/') AS CHAR(384)) FROM parents WHERE n=0
    UNION ALL
    SELECT p.id,t.root_id,t.depth+1,CONCAT(t.trail,p.id,'/')
    FROM tree t JOIN parents p ON p.parent_id=t.id AND p.n=1
    WHERE t.depth<32 AND LOCATE(CONCAT('/',p.id,'/'),t.trail)=0
), checked AS (
    SELECT p.id,p.parent_id,t.root_id,t.depth,t.trail,
        MAX(p.n>1) OVER() AS multiple,MAX(p.outside_family) OVER() AS cross_edge,
        MAX(t.id IS NULL) OVER() AS incomplete,MAX(t.depth) OVER() AS deepest
    FROM parents p LEFT JOIN tree t ON t.id=p.id
)
"""


def node_query(with_route: bool = False) -> str:
    extra = "route.reason," if with_route else ""
    join = "CROSS JOIN route" if with_route else ""
    return f"""
SELECT {extra}{DETAILS},s.family_id,c.*,e.evolve_condition
FROM checked c {join} JOIN sprite s ON s.id=c.id
{TYPE_JOINS}
LEFT JOIN evolution e ON e.to_sprite_id=c.id AND e.from_sprite_id=c.parent_id
"""


TREE_SQL = FOREST + node_query() + " ORDER BY c.root_id,c.trail"
# 起点路径是目标路径的前缀时才可达。沿途节点同时满足两端前缀条件。
PATH_SQL = (
    FOREST
    + """, route AS (
    SELECT a.trail AS origin,b.trail AS target,
      CASE WHEN dest.id IS NULL THEN '目标不存在或尚未实装'
           WHEN dest.family_id<>m.family_id THEN '目标属于其他家族'
           WHEN a.root_id<>b.root_id THEN '同族但属于不同的独立进化树'
           WHEN b.trail LIKE CONCAT(a.trail,'%') THEN ''
           WHEN a.trail LIKE CONCAT(b.trail,'%') THEN '不可逆向进化'
           ELSE '不同分支之间不可达' END AS reason
    FROM members m JOIN checked a ON a.id=m.id
    LEFT JOIN sprite dest ON dest.id=:target AND dest.implemented=1
    LEFT JOIN checked b ON b.id=dest.id
    WHERE m.id=:start
)
"""
    + node_query(with_route=True)
    + """
WHERE c.id=:start OR (c.trail LIKE CONCAT(route.origin,'%') AND route.target LIKE CONCAT(c.trail,'%'))
ORDER BY c.depth
"""
)


def validate(rows: Any) -> None:
    if not rows:
        raise HTTPException(404, "起点不存在或尚未实装")
    first = rows[0]
    if first.multiple:
        raise HTTPException(409, "进化关系异常，存在多个直接前代")
    if first.cross_edge:
        raise HTTPException(409, "进化关系异常，存在跨家族边")
    if first.incomplete:
        raise HTTPException(409, "进化关系异常，存在环路或路径超过 32 步")


def node(row: Any) -> TreeNode:
    return TreeNode(
        **specimen(row),
        root_id=row.root_id,
        depth=row.depth,
        parent_id=row.parent_id,
        condition=row.evolve_condition or None,
    )


@router.get(
    "/sprites/{sprite_id}/evolution-tree",
    summary="完整已实装家族森林，包含独立起点和进化条件",
)
def tree(sprite_id: SpriteId, db: SessionDep) -> FamilyTree:
    rows = db.execute(text(TREE_SQL), {"start": sprite_id}).mappings().all()
    validate(rows)
    return FamilyTree(
        family_id=rows[0].family_id,
        current_root=next(r.root_id for r in rows if r.id == sprite_id),
        roots=[r.id for r in rows if r.depth == 0],
        nodes=[node(r) for r in rows],
    )


@router.get("/evolution/path", summary="计算指定起点到目标精灵的有向路径")
def path(from_id: SpriteId, to_id: SpriteId, db: SessionDep) -> PathResult:
    rows = (
        db.execute(text(PATH_SQL), {"start": from_id, "target": to_id}).mappings().all()
    )
    validate(rows)
    reason = rows[0].reason
    if reason == "目标不存在或尚未实装":
        raise HTTPException(404, reason)
    if reason:
        return PathResult(reachable=False, reason=reason, steps=None, nodes=[])
    nodes = [node(r) for r in rows]
    nodes[0].parent_id = None
    nodes[0].condition = None
    return PathResult(
        reachable=True,
        reason="起点即目标" if from_id == to_id else "可达",
        steps=len(nodes) - 1,
        nodes=nodes,
    )
