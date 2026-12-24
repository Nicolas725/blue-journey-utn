"""La consulta KAG: qué álbumes del Catálogo semilla se conectan con uno, y por qué camino."""

from psycopg import AsyncConnection
from psycopg.rows import DictRow

from app.contracts.recommendations import CandidatePath

# Una fila por camino. El orden dentro de cada salto va de la conexión más fuerte a la más débil.
CANDIDATES = """
WITH credits AS (
    -- Quien solo produjo no cuenta: Alfred Lion uniría 8 discos de Blue Note que ya une el sello.
    SELECT album_id, musician_id, name, string_agg(instrument, ' y ' ORDER BY role) AS instruments
    FROM album_musicians
    JOIN musicians ON musicians.id = musician_id
    WHERE role <> 'producer'
    GROUP BY album_id, musician_id, name
),
selected AS (
    SELECT * FROM albums WHERE id = %(album_id)s
),
paths AS (
    SELECT
        1 AS hop, 'documentary_relation' AS connection_type, other.id AS album_id,
        ARRAY[selected.id, other.id] AS evidence_path,
        relation.documentary_explanation AS detail, relation.source_url
    FROM selected
    JOIN album_relations AS relation ON selected.id IN (relation.source_album_id, relation.target_album_id)
    JOIN albums AS other
        ON other.id IN (relation.source_album_id, relation.target_album_id) AND other.id <> selected.id

    UNION ALL
    SELECT
        1, 'shared_musician', other.id,
        ARRAY[selected.id, here.musician_id, other.id],
        format(
            '%%s: %%s en %%s; %%s en %%s', here.name, here.instruments, selected.title, there.instruments, other.title
        ),
        other.source_url
    FROM selected
    JOIN credits AS here ON here.album_id = selected.id
    JOIN credits AS there ON there.musician_id = here.musician_id AND there.album_id <> selected.id
    JOIN albums AS other ON other.id = there.album_id

    UNION ALL
    SELECT
        1, 'same_style', other.id,
        ARRAY[selected.id, styles.id, other.id],
        styles.name,
        other.source_url
    FROM selected
    JOIN album_styles AS here ON here.album_id = selected.id
    JOIN album_styles AS there ON there.style_id = here.style_id AND there.album_id <> selected.id
    JOIN styles ON styles.id = here.style_id
    JOIN albums AS other ON other.id = there.album_id

    UNION ALL
    SELECT
        1, 'same_label', other.id,
        ARRAY[selected.id, selected.label, other.id],
        selected.label,
        other.source_url
    FROM selected
    JOIN albums AS other ON other.label = selected.label AND other.id <> selected.id

    UNION ALL
    -- selected -(first)- middle -(bridge)- other. Si alguno de los dos músicos está en ambas puntas, ya es 1 salto.
    SELECT
        2, 'bridge_musician', other.id,
        ARRAY[selected.id, first.musician_id, middle.id, bridge.musician_id, other.id],
        format(
            '%%1$s tocó en %%2$s y en %%3$s; %%4$s, en %%3$s y en %%5$s',
            first.name, selected.title, middle.title, bridge.name, other.title
        ),
        other.source_url
    FROM selected
    JOIN credits AS first ON first.album_id = selected.id
    JOIN credits AS first_again ON first_again.musician_id = first.musician_id AND first_again.album_id <> selected.id
    JOIN albums AS middle ON middle.id = first_again.album_id
    JOIN credits AS bridge ON bridge.album_id = middle.id AND bridge.musician_id <> first.musician_id
    JOIN credits AS bridge_again
        ON bridge_again.musician_id = bridge.musician_id AND bridge_again.album_id NOT IN (selected.id, middle.id)
    JOIN albums AS other ON other.id = bridge_again.album_id
    WHERE NOT EXISTS (
        SELECT FROM credits
        WHERE (credits.album_id = selected.id AND credits.musician_id = bridge.musician_id)
           OR (credits.album_id = other.id AND credits.musician_id = first.musician_id)
    )
)
SELECT album_id, hop, connection_type, evidence_path, detail, source_url
FROM paths
ORDER BY
    hop,
    array_position(ARRAY['documentary_relation', 'shared_musician', 'same_style', 'same_label'], connection_type),
    album_id,
    evidence_path
"""


async def read_candidates(connection: AsyncConnection[DictRow], album_id: str) -> list[CandidatePath]:
    rows = await (await connection.execute(CANDIDATES, {"album_id": album_id})).fetchall()
    return [CandidatePath(**row) for row in rows]
