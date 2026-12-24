"""Los pedidos que comparten las pruebas, con los textos fijos de la webapp (docs/contratos/webapp-y-pruebas.md §12).

Para otra selección u otra vista: `ADD.model_copy(update={"selected_ids": [...]})`.
"""

from app.contracts.cowork import Constraints, IntentRequest

RECOMMEND = IntentRequest(
    selected_ids=["kind-of-blue-1959"],
    current_view="album_detail",
    human_intent="recomendame discos parecidos a este",
    constraints=Constraints(max_recommendations=3),
)
ADD = IntentRequest(
    selected_ids=["a-love-supreme-1965"],
    current_view="catalog",
    human_intent="agregá los discos seleccionados a mi biblioteca",
    constraints=Constraints(),
)
REMOVE = IntentRequest(
    selected_ids=["folk-singer-1964"],
    current_view="personal_library",
    human_intent="quitá los discos seleccionados de mi biblioteca",
    constraints=Constraints(),
)
