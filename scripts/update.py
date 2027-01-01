"""Run the whole yearly update: fetch, enrich, build."""
import build, enrich, fetch

if __name__ == "__main__":
    fetch.main()
    enrich.main()
    build.main()
