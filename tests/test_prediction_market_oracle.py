import pytest
import json
from gltest import get_contract_factory

def test_resolve_market_yes(gl_client, default_account):
    factory = get_contract_factory(contract_file_path='PredictionMarketOracle.py')
    contract = factory.deploy()

    # Mock web and LLM
    gl_client.provider.make_request(
        "sim_installMocks", 
        {
            "web_mocks": {
                "https://news.com/spacex": "SpaceX successfully launched Starship into orbit today without any issues."
            },
            "llm_mocks": {
                "SpaceX": {
                    "outcome": "YES", 
                    "confidence": 95, 
                    "reasoning": "The provided text clearly states SpaceX launched Starship successfully."
                }
            }
        }
    )

    # Execute market resolution
    contract.connect(default_account).resolve_market(
        args=["Did SpaceX launch Starship successfully?", "https://news.com/spacex"]
    ).transact()

    # Read state
    res_str = contract.get_resolution(args=["0"]).call()
    res = json.loads(res_str)
    
    assert res["outcome"] == "YES"
    assert res["confidence"] == 95
    assert res["market_question"] == "Did SpaceX launch Starship successfully?"

def test_resolve_market_unresolved(gl_client, default_account):
    factory = get_contract_factory(contract_file_path='PredictionMarketOracle.py')
    contract = factory.deploy()

    gl_client.provider.make_request(
        "sim_installMocks", 
        {
            "web_mocks": {
                "https://news.com/launch": "The launch is planned for next week. Officials are monitoring the weather."
            },
            "llm_mocks": {
                "launch": {
                    "outcome": "UNRESOLVED", 
                    "confidence": 85, 
                    "reasoning": "The event has not occurred yet. It is planned for next week."
                }
            }
        }
    )

    contract.connect(default_account).resolve_market(
        args=["Did the launch happen?", "https://news.com/launch"]
    ).transact()

    res_str = contract.get_resolution(args=["0"]).call()
    res = json.loads(res_str)
    
    assert res["outcome"] == "UNRESOLVED"
    assert res["confidence"] == 85

def test_resolve_market_empty_args(gl_client, default_account):
    factory = get_contract_factory(contract_file_path='PredictionMarketOracle.py')
    contract = factory.deploy()

    with pytest.raises(Exception):
        contract.connect(default_account).resolve_market(
            args=["", "https://news.com/launch"]
        ).call()
