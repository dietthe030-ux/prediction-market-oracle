# v0.2.16
# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
from genlayer import *
import json
import typing
from dataclasses import dataclass

# PredictionMarketOracle - Resolves markets based on news consensus.

@allow_storage
@dataclass
class ResolutionRecord:
    market_question: str
    news_urls: str
    outcome: str         # YES | NO | UNRESOLVED
    confidence: bigint   # 0-100
    reasoning: str

def _norm_outcome(raw: str) -> str:
    v = str(raw or "").strip().upper()
    if "YES" in v:
        return "YES"
    if "NO" in v:
        return "NO"
    return "UNRESOLVED"

def _band(c: typing.Any) -> int:
    try:
        val = int(c)
    except Exception:
        val = 0
    # Bands: 0-35 (Low), 35-80 (Medium), 80-100 (High)
    if val < 35:
        return 0
    elif val < 80:
        return 1
    return 2

class Contract(gl.Contract):
    resolutions: TreeMap[str, ResolutionRecord]
    next_id: bigint

    def __init__(self):
        self.next_id = bigint(0)

    @gl.public.write
    def resolve_market(self, market_question: str, news_urls: str) -> None:
        if not market_question or not market_question.strip():
            raise gl.vm.UserError("market_question must not be empty")
        if not news_urls or not news_urls.strip():
            raise gl.vm.UserError("news_urls must not be empty")

        q = market_question.strip()
        urls_str = news_urls.strip()
        
        def leader_fn() -> str:
            # We split by comma and process up to 3 URLs to avoid large token size
            raw_urls = urls_str.split(',')
            valid_urls = []
            for raw_u in raw_urls:
                u = raw_u.strip()
                if u.startswith("http://") or u.startswith("https://"):
                    valid_urls.append(u)
            
            if len(valid_urls) == 0:
                raise gl.vm.UserError("No valid http/https URLs provided")
            
            if len(valid_urls) > 3:
                valid_urls = valid_urls[:3]

            combined_evidence = ""
            for u in valid_urls:
                page = gl.nondet.web.render(u, mode="text")
                # Append up to 3000 chars per page
                combined_evidence += f"Source: {u}\nContent: {(page or '')[:3000]}\n---\n"
            
            prompt = f"""You are an impartial prediction market resolver.
MARKET QUESTION: {q}

LIVE NEWS EVIDENCE:
---
{combined_evidence}
---
Analyze the evidence. Has the event in the market question clearly occurred or definitely not occurred according to the news?
If the evidence confirms it happened, outcome is YES.
If the evidence confirms it did not happen or failed, outcome is NO.
If the evidence is conflicting, unclear, or the event has not happened yet, outcome is UNRESOLVED.

Respond ONLY as JSON:
{{"outcome":"YES"|"NO"|"UNRESOLVED","confidence":<integer 0-100>,"reasoning":"<one or two sentences clearly explaining the decision>"}}"""
            
            res = gl.nondet.exec_prompt(prompt, response_format="json")
            
            outcome_val = _norm_outcome(res.get("outcome", "UNRESOLVED"))
            try:
                conf = int(res.get("confidence", 0))
            except Exception:
                conf = 0
            conf = max(0, min(100, conf))
            reasoning_str = str(res.get("reasoning", "")).strip()[:400]
            
            return json.dumps({
                "outcome": outcome_val,
                "confidence": conf,
                "reasoning": reasoning_str
            }, sort_keys=True)

        def validator_fn(leader_res: typing.Any) -> bool:
            if not isinstance(leader_res, str):
                return False
            try:
                leader = json.loads(leader_res)
            except Exception:
                return False
            
            mine_str = leader_fn()
            mine = json.loads(mine_str)
            
            if _norm_outcome(leader.get("outcome")) != _norm_outcome(mine.get("outcome")):
                return False
            
            if _band(leader.get("confidence")) != _band(mine.get("confidence")):
                return False
                
            return True

        raw_result = gl.vm.run_nondet_unsafe(leader_fn, validator_fn)
        parsed = json.loads(raw_result)
        
        rid = str(self.next_id)
        self.resolutions[rid] = ResolutionRecord(
            market_question=q,
            news_urls=urls_str,
            outcome=_norm_outcome(parsed.get("outcome")),
            confidence=bigint(max(0, min(100, int(parsed.get("confidence", 0))))),
            reasoning=str(parsed.get("reasoning", "")).strip()[:400] or "No rationale provided."
        )
        self.next_id = self.next_id + bigint(1)

    @gl.public.view
    def get_resolution(self, resolution_id: str) -> str:
        if resolution_id not in self.resolutions:
            raise gl.vm.UserError("resolution not found")
        r = self.resolutions[resolution_id]
        return json.dumps({
            "id": resolution_id,
            "market_question": r.market_question,
            "news_urls": r.news_urls,
            "outcome": r.outcome,
            "confidence": int(r.confidence),
            "reasoning": r.reasoning
        })
