from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .domain.models import NFA, SimulationRequest, RandomTestsRequest
from .domain.validation import validate_nfa
from .domain.completion import complete_nfa
from .domain.simulator import simulate
from .services.demos import list_demos, get_demo
from .engine.minimizer import minimize_nfa

app = FastAPI(
    title="Interactive NFA Minimizer API",
    version="0.5.0",
    description="Interactive NFA construction, research-based minimization, simulation, and algorithm exploration."
)

app.add_middleware(
    CORSMiddleware,
    # Development LAN access: localhost and private IPv4 ranges only.
    # The app does not use cookie-based authentication, so credentials stay disabled.
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_origin_regex=(
        r"^https?://(localhost|127\.0\.0\.1|"
        r"10(?:\.\d{1,3}){3}|"
        r"192\.168(?:\.\d{1,3}){2}|"
        r"172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})"
        r"(:\d+)?$"
    ),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/v1/health")
def health():
    return {"status": "ok", "version": "0.5.0"}

@app.get("/api/v1/demos")
def demos():
    return list_demos()

@app.get("/api/v1/demos/{demo_id}")
def demo(demo_id: str):
    try:
        item = get_demo(demo_id)
        return {
            "id": demo_id,
            "title": item["title"],
            "difficulty": item["difficulty"],
            "description": item["description"],
            "tags": item["tags"],
            "nfa": item["nfa"].model_dump(),
            "tests": item["tests"]
        }
    except KeyError:
        raise HTTPException(status_code=404, detail="Demo not found.")

@app.post("/api/v1/nfas/validate")
def validate(nfa: NFA):
    return validate_nfa(nfa).model_dump()

@app.post("/api/v1/nfas/complete")
def complete(nfa: NFA):
    try:
        return complete_nfa(nfa).model_dump()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

@app.post("/api/v1/nfas/simulate")
def simulate_word(request: SimulationRequest):
    validation = validate_nfa(request.nfa)
    if not validation.valid:
        raise HTTPException(
            status_code=422,
            detail={"message": "NFA has validation errors.", "issues": [i.model_dump() for i in validation.issues]}
        )
    try:
        return simulate(request.nfa, request.tokens).model_dump()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

@app.post("/api/v1/nfas/generate-tests")
def generate_tests(request: RandomTestsRequest):
    import random
    if request.max_length < request.min_length:
        raise HTTPException(status_code=422, detail="max_length must be >= min_length.")
    validation = validate_nfa(request.nfa)
    if not validation.valid:
        raise HTTPException(status_code=422, detail="NFA has validation errors.")
    rng = random.Random(request.seed)
    generated = []
    for index in range(request.count):
        length = rng.randint(request.min_length, request.max_length)
        tokens = [rng.choice(request.nfa.alphabet) for _ in range(length)]
        result = simulate(request.nfa, tokens)
        generated.append({
            "id": index + 1,
            "tokens": tokens,
            "accepted": result.accepted,
            "explanation": result.explanation
        })
    return {"seed": request.seed, "tests": generated}

@app.post("/api/v1/nfas/minimize")
def minimize(
    nfa: NFA,
    include_trace: bool = True,
    max_trace_events: int = 100000,
    verify: bool = True,
    use_signatures: bool = True,
):
    if max_trace_events < 0 or max_trace_events > 500000:
        raise HTTPException(status_code=422, detail="max_trace_events must be between 0 and 500000.")
    try:
        return minimize_nfa(
            nfa,
            include_trace=include_trace,
            max_trace_events=max_trace_events,
            verify=verify,
            use_signatures=use_signatures,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
