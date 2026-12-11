"""List public project resources or copy one to stdout using Python 3.

    python tools/read_project_resource.py
    python tools/read_project_resource.py NeuroTranslation
    python tools/read_project_resource.py NeuroTranslation turning-lift-results
    python tools/read_project_resource.py Papers-and-Publications brain2body-simple > paper.html
    python tools/read_project_resource.py Papers-and-Publications brain2body-simple-pdf > paper.pdf

Each run reads the current catalog. To list another file, add a ReadAction to
the project's agent-resources.json. Keep its identifier stable if the address
changes. Check the response type, credits and any published checksum. A new
project also needs an entry in the central catalog and a discovery link from
its public home. Add a file host to HOSTS when a new project uses it.
"""
import argparse
from contextlib import contextmanager
import json
import shutil
import sys
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

CATALOG = "https://eliminatenoise.github.io/NeuroTranslation/projects/catalog.json"
HOSTS = {"eliminatenoise.github.io", "raw.githubusercontent.com", "api.github.com"}


def check_address(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc not in HOSTS:
        raise ValueError("The resource must use one of the public project file hosts.")


class ProjectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_address(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


@contextmanager
def open_resource(url, media):
    check_address(url)
    with build_opener(ProjectRedirects()).open(url, timeout=30) as response:
        if response.headers.get_content_type() != media:
            raise ValueError(f"Expected {media} at {url}.")
        yield response


def read_record(url):
    with open_resource(url, "application/json") as response:
        return json.load(response)


def choose(items, key):
    for item in items:
        if item["identifier"] == key:
            return item
    raise ValueError(f"Unknown identifier {key!r}. Run without this argument to list the choices.")


def list_items(items):
    for item in items:
        print(item["identifier"], item["name"], sep="\t")


def run(project=None, resource=None):
    catalog = read_record(CATALOG)
    projects = catalog["hasPart"]
    if project is None:
        list_items(projects)
        return
    record = read_record(choose(projects, project)["@id"])
    actions = record["potentialAction"]
    if resource is None:
        list_items(actions)
        return
    action = choose(actions, resource)
    target = action["target"]
    if action["@type"] != "ReadAction" or target["httpMethod"] != "GET":
        raise ValueError("This client reads published files using GET.")
    media = target["contentType"]
    if sys.stdout.isatty() and media == "application/pdf":
        raise ValueError("Redirect stdout to a file to save this PDF.")
    with open_resource(target["urlTemplate"], media) as response:
        shutil.copyfileobj(response, sys.stdout.buffer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", nargs="?")
    parser.add_argument("resource", nargs="?")
    args = parser.parse_args()
    try:
        run(args.project, args.resource)
    except (OSError, URLError, KeyError, ValueError) as error:
        parser.exit(1, f"{error}\n")
