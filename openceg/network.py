"""TLS certificate bundle for portable builds; verification always enabled."""
import ssl
import certifi
import urllib.request
def https_handler():
    return urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=certifi.where()))
def urlopen(request,timeout):
    return urllib.request.build_opener(https_handler()).open(request,timeout=timeout)
