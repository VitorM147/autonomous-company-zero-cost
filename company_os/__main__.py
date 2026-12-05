"""Host entrypoint. Subscriptions are visible here, not inside the default container."""

from company_os.config import settings


def main() -> None:
    import uvicorn

    uvicorn.run(
        "company_os.app:app",
        host=settings.host,
        port=settings.port,
        reload=False,
    )


if __name__ == "__main__":
    main()
