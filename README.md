# PredictionMarketOracle

PredictionMarketOracle is an Intelligent Contract built for GenLayer that acts as a decentralized oracle for prediction markets, sports betting, and derivatives. 

Instead of relying on a centralized trusted party or a slow voting mechanism to resolve a market, this contract utilizes GenLayer's non-deterministic AI consensus to dynamically read news sources and come to an objective conclusion on real-world events.

This contract is a pure standalone primitive, meaning it does not include a frontend and is meant to be integrated into other decentralized applications that require real-world event resolution.

## Features

- **Dynamic News Parsing**: Connects to the web to read real-time news sources provided by the caller.
- **AI-Powered Resolution**: Evaluates the gathered evidence against the specific market question using LLMs.
- **Optimistic Democracy**: Validates results using GenLayer's unique AI consensus via a robust custom equivalence principle (meaning-based comparison, rather than strict format).
- **Graceful Fallbacks**: Correctly categorizes events that haven't occurred yet or have conflicting sources as `UNRESOLVED`.

## API

### Public Write Methods

- `resolve_market(market_question: str, news_urls: str) -> None`
  Triggers a non-deterministic transaction to resolve a market.
  - `market_question`: A clear, objective question about a real-world event (e.g., "Did SpaceX successfully launch Starship in May?").
  - `news_urls`: A comma-separated list of web URLs pointing to reliable news sources or evidence. (The contract will process up to the first 3 valid HTTP/HTTPS URLs).

### Public View Methods

- `get_resolution(resolution_id: str) -> str`
  Retrieves the JSON representation of the resolution record.
  - `resolution_id`: The ID of the resolution to fetch.
  - **Returns**: A JSON string containing `id`, `market_question`, `news_urls`, `outcome` ("YES", "NO", or "UNRESOLVED"), `confidence` (0-100), and `reasoning`.

## How the Consensus Works

This contract uses GenLayer's most powerful consensus tool: `gl.vm.run_nondet_unsafe(leader_fn, validator_fn)`.

1. **Leader Role**: The leader node receives the market question and URLs, fetches the live webpage text, and queries its local LLM. It outputs a JSON containing the perceived `outcome`, `confidence`, and `reasoning`.
2. **Validator Role**: Other nodes run the validator function. Instead of strictly comparing the JSON strings (which would fail due to different reasoning texts or minor variations), the validator:
   - Parses the outcome and standardizes it (`YES`, `NO`, or `UNRESOLVED`). It ensures the leader's outcome matches its own LLM's conclusion.
   - Places the confidence score into bands (Low: 0-35, Medium: 35-80, High: 80-100) and ensures the leader's confidence falls within the same band.
3. **Agreement**: If the outcome and confidence bands match, the validator votes to accept the leader's proposal.

## Deployment Instructions (GenLayer Studio)

1. Open [GenLayer Studio](https://studio.genlayer.com).
2. Click **Create New Contract**.
3. Copy the entire contents of `contracts/PredictionMarketOracle.py` and paste it into the editor.
4. The file is guaranteed to be 100% pure ASCII, compliant with GenLayer's rules.
5. Compile and deploy the contract using the Studio interface.
6. Verify the deployment result is `SUCCESS`.

## Testing Locally

This project uses `genlayer-test`.

1. Install `genlayer` and `pytest`.
2. Run tests from the project root:
   ```bash
   pytest tests/test_prediction_market_oracle.py
   ```
The tests heavily utilize `contract.sim_installMocks` to simulate web rendering and LLM execution before running non-deterministic transactions.

## Submitting to the Portal

To submit this contract to the GenLayer Builder Portal for the "Intelligent Contracts" track (0-300 points):

1. Make sure you have successfully deployed the contract on GenLayer Studio and have the Contract Address.
2. Go to the GenLayer Builder Portal submission form.
3. Select the **Intelligent Contracts** track.
4. Provide the link to your public GitHub repository containing this project.
5. Provide the Contract Address obtained from Studio.
6. Explain that this is a "Standalone Primitive" designed to resolve real-world prediction markets using a custom validator function with semantic equivalence.
