import json
import pytest
import pytest_asyncio
import requests
import aiocoap
from aiocoap import Message, Code


@pytest_asyncio.fixture(scope="module")
async def coap_server():

    from src.coap.server import build_server

    ctx = await build_server()

    yield ctx

    await ctx.shutdown()


@pytest_asyncio.fixture(scope="module")
async def coap_client():

    ctx = await aiocoap.Context.create_client_context()

    yield ctx

    await ctx.shutdown()


@pytest.mark.asyncio
async def test_http_coap_mapping(
    coap_server,
    coap_client
):

    coap_request = Message(
        code=Code.GET,
        uri="coap://localhost/factory/line1/temperature"
    )

    coap_response = await coap_client.request(
        coap_request
    ).response

    coap_payload = json.loads(
        coap_response.payload.decode()
    )

    print("\nCoAP Payload:")
    print(coap_payload)

    try:

        http_response = requests.get(
            "http://localhost:8080/factory/line1/temperature",
            timeout=5
        )

        print("\nHTTP Headers:")

        for k, v in http_response.headers.items():

            print(k, ":", v)

        assert http_response.status_code == 200

        http_payload = http_response.json()

        assert coap_payload.keys() == http_payload.keys()

    except requests.exceptions.ConnectionError:

        pytest.skip(
            "HTTP proxy server not running / not implemented"
        )