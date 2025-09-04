from .io_base import HitlIO
from .types import HitlRequest, HitlResponse, HitlDecision

class CliHitlIO(HitlIO):
    def ask(self, req: HitlRequest) -> HitlResponse:
        print(f"\n=== HITL Gate: {req['gate_id']} ===")
        print(req["prompt"])
        for i, opt in enumerate(req["menu"], 1):
            print(f"  {i}) {opt}")
        
        while True:
            try:
                sel = int(input("Choose: ").strip()) - 1
                if 0 <= sel < len(req["menu"]):
                    break
                print(f"Please choose 1-{len(req['menu'])}")
            except ValueError:
                print("Please enter a number")
        
        decision = req["menu"][sel]
        values = {}
        for f in req.get("fields", []):
            values[f] = input(f"{f}: ").rstrip("\n")
        
        # CRITICAL: Echo back resume token for idempotency
        return {
            "decision": HitlDecision(decision),
            "values": values,
            "resume_token": req.get("resume_token", ""),  # Echo back
        }

