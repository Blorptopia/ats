from fastapi import Request
from fastapi.templating import Jinja2Templates


async def get_templates(request: Request) -> Jinja2Templates:
    app = request.app
    if (templates := getattr(app.state, "templates", None)) is not None:
        return templates
    templates = Jinja2Templates("templates")
    app.state["templates"] = templates
    return templates
