"""Job-hunt copilot: applications, profile facts, and evidence-grounded fit scoring."""

__all__ = ["router"]


def __getattr__(name: str):
    if name == "router":
        from deezy.copilot.router import router

        return router
    raise AttributeError(name)
