# Design Document: CarbonLens

## Overview

CarbonLens is a serverless web application that analyzes the carbon footprint of source code files using AI. Users upload source code through a static frontend hosted on Amazon S3, which triggers an AWS Lambda function. The Lambda invokes Amazon Bedrock (Claude Sonnet) to analyze the code's energy efficiency and returns a structured JSON report containing a carbon score, identified inefficiencies, CO2 estimates, and actionable recommendations. The frontend polls for results and displays them in a visual dashboard with color-coded scoring.

The architecture follows an event-driven serverless pattern: S3 events trigger Lambda execution, eliminating the need for always-on infrastructure. This keeps costs minimal and aligns with the sustainability theme of the application itself.

## Architecture

```mermaid
graph TD
    User[User Browser] -->|1. Upload .py/.js file| S3Static[S3 Static Website<br/>index.html + assets]
    S3Static -->|2. PUT uploads/filename| S3Bucket[S3 Bucket<br/>us-west-2]
    S3Bucket -->|3. S3 Event Notification<br/>ObjectCreated:Put| Lambda[AWS Lambda<br/>Python 3.12]
    Lambda -->|4. Read uploaded file| S3Bucket
    Lambda -->|5. InvokeModel| Bedrock[Amazon Bedrock<br/>Claude Sonnet]
    Bedrock -->|6. JSON response| Lambda
    Lambda -->|7. Write result.json| S3Bucket
    User -->|8. Poll GET result.json| S3Bucket
    
    subgraph AWS Region us-west-2
        S3Bucket
        Lambda
        Bedrock
    end
    
    subgraph IAM Permissions
        LambdaRole[Lambda Execution Role]
        LambdaRole -->|s3:GetObject<br/>s3:PutObject| S3Bucket
        LambdaRole -->|bedrock:InvokeModel| Bedrock
    end
```

## Sequence Diagrams

### Main Flow: File Upload and Analysis

```mermaid
sequenceDiagram
    participant U as User Browser
    participant S3 as S3 Bucket
    participant L as Lambda Function
    participant B as Amazon Bedrock

    U->>S3: PUT /uploads/{filename}
    Note over S3: S3 Event Notification fires
    S3->>L: Invoke (s3:ObjectCreated:Put)
    L->>S3: GetObject(uploads/{filename})
    S3-->>L: File content (source code)
    L->>L: Validate file size & content
    L->>B: InvokeModel(claude-sonnet-4-5, prompt + code)
    B-->>L: JSON analysis response
    L->>L: Parse & validate JSON structure
    L->>S3: PutObject(results/{filename}_result.json)
    S3-->>L: 200 OK
    Note over U: Frontend polls every 3s
    U->>S3: GET /results/{filename}_result.json
    S3-->>U: JSON result
    U->>U: Render dashboard
```

### Frontend Polling Flow

```mermaid
sequenceDiagram
    participant U as User Browser
    participant S3 as S3 Bucket

    U->>S3: PUT /uploads/mycode.py
    loop Every 3 seconds (max 60s)
        U->>S3: GET /results/mycode.py_result.json
        alt Result not ready
            S3-->>U: 404 Not Found
            U->>U: Show "Analyzing..." spinner
        else Result ready
            S3-->>U: 200 + JSON body
            U->>U: Parse JSON, render dashboard
        end
    end
    Note over U: Timeout after 60s → show error
```

## Components and Interfaces

### Component 1: Static Frontend (index.html)

**Purpose**: Provides the user interface for file upload, progress indication, and result visualization.

**Interface**:
```python
# Frontend JavaScript API (conceptual)
class CarbonLensFrontend:
    BUCKET_URL: str = "https://{bucket}.s3.us-west-2.amazonaws.com"
    POLL_INTERVAL_MS: int = 3000
    MAX_POLL_ATTEMPTS: int = 20  # 60 seconds total

    def upload_file(self, file: File) -> None:
        """Upload file to S3 uploads/ prefix via presigned URL or direct PUT."""
        ...

    def poll_result(self, filename: str) -> Optional[CarbonResult]:
        """Poll S3 for result JSON, return parsed result or None."""
        ...

    def render_dashboard(self, result: CarbonResult) -> None:
        """Render the carbon score dashboard with visual elements."""
        ...
```

**Responsibilities**:
- File selection and upload to S3 `uploads/` prefix
- Polling `results/` prefix for analysis output
- Rendering color-coded circular score (green < 40, orange 40-70, red > 70)
- Displaying issues list, CO2 estimate, and quick wins cards
- Handling timeout and error states

### Component 2: Lambda Function (lambda_function.py)

**Purpose**: Orchestrates the analysis pipeline — reads uploaded code, invokes Bedrock, validates response, and stores results.

**Interface**:
```python
from typing import TypedDict

class LambdaEvent(TypedDict):
    Records: list[S3EventRecord]

class S3EventRecord(TypedDict):
    s3: S3EventDetail

class S3EventDetail(TypedDict):
    bucket: BucketInfo
    object: ObjectInfo

class BucketInfo(TypedDict):
    name: str

class ObjectInfo(TypedDict):
    key: str
    size: int

def lambda_handler(event: LambdaEvent, context) -> dict:
    """Main Lambda entry point triggered by S3 ObjectCreated event."""
    ...
```

**Responsibilities**:
- Parse S3 event notification to extract bucket and key
- Read uploaded source code from S3
- Validate file size (reject files > 100KB to stay within Bedrock limits)
- Construct prompt and invoke Bedrock with rate limiting
- Parse and validate the JSON response from Bedrock
- Write validated result to S3 `results/` prefix
- Handle errors gracefully (write error JSON on failure)

### Component 3: Amazon Bedrock Integration

**Purpose**: AI inference layer that analyzes source code for energy efficiency patterns.

**Interface**:
```python
class BedrockClient:
    MODEL_ID: str = "anthropic.claude-sonnet-4-5-20250514"
    MAX_TOKENS: int = 1024
    REGION: str = "us-west-2"

    def invoke_model(self, code: str) -> CarbonResult:
        """Send code to Bedrock for analysis, return structured result."""
        ...
```

**Responsibilities**:
- Construct properly formatted Bedrock API request
- Enforce rate limiting (< 1 RPS)
- Parse model response and extract JSON
- Handle Bedrock throttling and errors

## Data Models

### CarbonResult

```python
from dataclasses import dataclass

@dataclass
class CarbonResult:
    carbon_score: int          # 0-100, where 100 = most energy-intensive
    main_issues: list[str]     # Exactly 3 strings describing inefficiencies
    estimated_co2: str         # Human-readable CO2 estimate
    quick_wins: list[str]      # Exactly 2 actionable recommendations

    def to_json(self) -> str:
        """Serialize to JSON string for S3 storage."""
        ...

    @classmethod
    def from_json(cls, raw: str) -> "CarbonResult":
        """Parse from Bedrock response JSON string."""
        ...
```

**Validation Rules**:
- `carbon_score` must be an integer in range [0, 100]
- `main_issues` must contain exactly 3 non-empty strings
- `estimated_co2` must be a non-empty string
- `quick_wins` must contain exactly 2 non-empty strings

### ErrorResult

```python
@dataclass
class ErrorResult:
    error: bool = True
    message: str = ""
    timestamp: str = ""
```

**Validation Rules**:
- `error` is always `True`
- `message` is a human-readable error description
- `timestamp` is ISO 8601 format

### S3 Bucket Structure

```
carbon-lens-bucket/
├── index.html              # Static frontend
├── style.css               # Frontend styles
├── app.js                  # Frontend JavaScript
├── uploads/                # User-uploaded source files
│   └── {filename}          # Raw source code file
└── results/                # Analysis results
    └── {filename}_result.json  # JSON analysis output
```

## Algorithmic Pseudocode

### Main Lambda Processing Algorithm

```python
ALGORITHM process_upload(event: LambdaEvent) -> dict:
    """
    Main processing pipeline triggered by S3 upload event.
    """
    INPUT: event containing S3 bucket name and object key
    OUTPUT: dict with statusCode and body

    # Step 1: Extract event details
    record = event["Records"][0]
    bucket = record["s3"]["bucket"]["name"]
    key = record["s3"]["object"]["key"]

    # Step 2: Validate the upload
    ASSERT key.startswith("uploads/")
    filename = key.removeprefix("uploads/")
    ASSERT len(filename) > 0

    # Step 3: Read source code from S3
    source_code = s3_client.get_object(Bucket=bucket, Key=key)
    content = source_code["Body"].read().decode("utf-8")

    # Step 4: Validate content
    ASSERT len(content) <= 102400  # 100KB max
    ASSERT len(content) > 0

    # Step 5: Invoke Bedrock for analysis
    result = invoke_bedrock_analysis(content)

    # Step 6: Validate result structure
    ASSERT validate_carbon_result(result)

    # Step 7: Write result to S3
    result_key = f"results/{filename}_result.json"
    s3_client.put_object(
        Bucket=bucket,
        Key=result_key,
        Body=json.dumps(result),
        ContentType="application/json"
    )

    RETURN {"statusCode": 200, "body": "Analysis complete"}
```

### Bedrock Invocation Algorithm

```python
ALGORITHM invoke_bedrock_analysis(code: str) -> dict:
    """
    Invoke Amazon Bedrock with the carbon analysis prompt.
    """
    INPUT: code - source code string to analyze
    OUTPUT: dict matching CarbonResult schema

    # Step 1: Construct the prompt
    prompt = (
        "Analyze this code and return ONLY a JSON with:\n"
        "- carbon_score: number from 0 to 100 (100 = most energy-intensive)\n"
        "- main_issues: array of 3 strings describing the main inefficiencies\n"
        "- estimated_co2: short string estimating the environmental impact\n"
        "- quick_wins: array of 2 actionable recommendations to reduce footprint\n"
        f"Code: {code}"
    )

    # Step 2: Build Bedrock request body
    request_body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 1024,
        "messages": [
            {"role": "user", "content": prompt}
        ]
    }

    # Step 3: Invoke model
    response = bedrock_client.invoke_model(
        modelId="anthropic.claude-sonnet-4-5-20250514",
        contentType="application/json",
        accept="application/json",
        body=json.dumps(request_body)
    )

    # Step 4: Parse response
    response_body = json.loads(response["body"].read())
    content_text = response_body["content"][0]["text"]

    # Step 5: Extract JSON from response
    result = extract_json(content_text)

    RETURN result
```

### JSON Extraction Algorithm

```python
ALGORITHM extract_json(text: str) -> dict:
    """
    Extract JSON object from Bedrock response text.
    Handles cases where JSON is wrapped in markdown code blocks.
    """
    INPUT: text - raw response text from Bedrock
    OUTPUT: parsed dict

    # Try direct JSON parse first
    TRY:
        RETURN json.loads(text)
    EXCEPT JSONDecodeError:
        PASS

    # Try extracting from markdown code block
    IF "```json" IN text:
        start = text.index("```json") + 7
        end = text.index("```", start)
        json_str = text[start:end].strip()
        RETURN json.loads(json_str)

    IF "```" IN text:
        start = text.index("```") + 3
        end = text.index("```", start)
        json_str = text[start:end].strip()
        RETURN json.loads(json_str)

    # Try finding JSON object boundaries
    start = text.index("{")
    end = text.rindex("}") + 1
    json_str = text[start:end]
    RETURN json.loads(json_str)
```

## Key Functions with Formal Specifications

### Function 1: lambda_handler()

```python
def lambda_handler(event: dict, context) -> dict:
    """Main Lambda entry point."""
```

**Preconditions:**
- `event` contains at least one record in `event["Records"]`
- `event["Records"][0]["s3"]["bucket"]["name"]` is a valid S3 bucket name
- `event["Records"][0]["s3"]["object"]["key"]` starts with `"uploads/"`
- Lambda has IAM permissions for `s3:GetObject`, `s3:PutObject`, and `bedrock:InvokeModel`

**Postconditions:**
- On success: A file `results/{filename}_result.json` exists in S3 with valid CarbonResult JSON
- On failure: A file `results/{filename}_result.json` exists in S3 with valid ErrorResult JSON
- Return value has `statusCode` of 200 (success) or 500 (error)
- No side effects beyond S3 writes

**Loop Invariants:** N/A (no loops in main handler)

### Function 2: invoke_bedrock_analysis()

```python
def invoke_bedrock_analysis(code: str) -> dict:
    """Invoke Bedrock and return parsed analysis result."""
```

**Preconditions:**
- `code` is a non-empty string with length ≤ 102,400 characters
- `code` does not contain personal or sensitive data
- Bedrock service is available in us-west-2
- Rate limit not exceeded (< 1 RPS)

**Postconditions:**
- Returns a dict with keys: `carbon_score`, `main_issues`, `estimated_co2`, `quick_wins`
- `carbon_score` is an integer in [0, 100]
- `main_issues` is a list of exactly 3 non-empty strings
- `estimated_co2` is a non-empty string
- `quick_wins` is a list of exactly 2 non-empty strings
- Raises `BedrockAnalysisError` if model invocation fails or response is malformed

**Loop Invariants:** N/A

### Function 3: validate_carbon_result()

```python
def validate_carbon_result(result: dict) -> bool:
    """Validate that a dict conforms to the CarbonResult schema."""
```

**Preconditions:**
- `result` is a dict (not None)

**Postconditions:**
- Returns `True` if and only if:
  - `result["carbon_score"]` is int and 0 ≤ value ≤ 100
  - `result["main_issues"]` is a list of exactly 3 non-empty strings
  - `result["estimated_co2"]` is a non-empty string
  - `result["quick_wins"]` is a list of exactly 2 non-empty strings
- Returns `False` otherwise
- No mutations to input

**Loop Invariants:**
- For validation loops over list items: all previously checked items are non-empty strings

### Function 4: extract_json()

```python
def extract_json(text: str) -> dict:
    """Extract and parse JSON from potentially wrapped text."""
```

**Preconditions:**
- `text` is a non-empty string
- `text` contains at least one valid JSON object

**Postconditions:**
- Returns a parsed dict representing the first complete JSON object found
- Raises `ValueError` if no valid JSON can be extracted
- No mutations to input

**Loop Invariants:** N/A

## Example Usage

```python
import json
import boto3

# Example 1: Lambda handler invocation (simulated S3 event)
event = {
    "Records": [{
        "s3": {
            "bucket": {"name": "carbon-lens-bucket"},
            "object": {"key": "uploads/example.py", "size": 1024}
        }
    }]
}
result = lambda_handler(event, None)
assert result["statusCode"] == 200

# Example 2: Direct Bedrock analysis
code = """
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)
"""
analysis = invoke_bedrock_analysis(code)
# Expected output:
# {
#     "carbon_score": 85,
#     "main_issues": [
#         "Exponential time complexity O(2^n) wastes CPU cycles",
#         "No memoization causes redundant recalculations",
#         "Recursive calls create excessive stack frames"
#     ],
#     "estimated_co2": "~0.5g CO2 per 1000 calls for n>30",
#     "quick_wins": [
#         "Use iterative approach or memoization to reduce from O(2^n) to O(n)",
#         "Cache results with @functools.lru_cache for repeated calls"
#     ]
# }

# Example 3: Validation
assert validate_carbon_result(analysis) == True

invalid = {"carbon_score": 150, "main_issues": ["only one"]}
assert validate_carbon_result(invalid) == False

# Example 4: Frontend polling (JavaScript conceptual)
# async function pollResult(filename) {
#     const url = `${BUCKET_URL}/results/${filename}_result.json`;
#     for (let i = 0; i < 20; i++) {
#         const resp = await fetch(url);
#         if (resp.ok) return await resp.json();
#         await sleep(3000);
#     }
#     throw new Error("Analysis timed out");
# }
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: CarbonResult Validation Correctness

*For any* dictionary input, the Validator SHALL return true if and only if carbon_score is an integer in [0, 100], main_issues is a list of exactly 3 non-empty strings, estimated_co2 is a non-empty string, and quick_wins is a list of exactly 2 non-empty strings. The Validator SHALL not mutate the input.

**Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5, 5.6**

### Property 2: JSON Extraction Round-Trip

*For any* valid JSON object, wrapping it in any supported format (raw JSON, markdown code block with json tag, plain markdown code block, or embedded in surrounding text) and passing it to the JSON_Extractor SHALL produce a parsed dictionary equivalent to the original object.

**Validates: Requirements 4.1, 4.2, 4.3, 4.4**

### Property 3: JSON Extraction Error on Invalid Input

*For any* string that does not contain a valid JSON object, the JSON_Extractor SHALL raise a ValueError.

**Validates: Requirements 4.5**

### Property 4: Color Mapping Consistency

*For any* score in [0, 100], the color mapping SHALL assign exactly one color: green if score < 40, orange if 40 ≤ score ≤ 70, red if score > 70. The mapping is exhaustive and mutually exclusive.

**Validates: Requirements 8.2, 8.3, 8.4**

### Property 5: CarbonResult Serialization Round-Trip

*For any* valid CarbonResult object, serializing via to_json() and then deserializing via from_json() SHALL produce an object equivalent to the original.

**Validates: Requirements 11.1, 11.2, 11.3**

### Property 6: No Data Leakage

*For any* source code input processed by the Lambda_Function, the resulting CarbonResult or ErrorResult written to S3 SHALL not contain the original source code content.

**Validates: Requirements 10.4**

### Property 7: Error Containment

*For any* Lambda_Function invocation that encounters an error at any stage, an ErrorResult JSON SHALL be written to S3 containing an error field set to true, a message field with a human-readable description, and a timestamp field in ISO 8601 format.

**Validates: Requirements 6.2, 6.4**

### Property 8: File Size Validation

*For any* uploaded file, the Lambda_Function SHALL accept files that are non-empty and do not exceed 102,400 bytes, and SHALL reject files that are empty or exceed 102,400 bytes by writing an appropriate ErrorResult.

**Validates: Requirements 2.3, 2.4**

## Error Handling

### Error Scenario 1: File Too Large

**Condition**: Uploaded file exceeds 100KB
**Response**: Lambda writes ErrorResult with message "File exceeds maximum size of 100KB"
**Recovery**: User is shown error message and prompted to upload a smaller file

### Error Scenario 2: Bedrock Throttling

**Condition**: Bedrock returns ThrottlingException (rate limit exceeded)
**Response**: Lambda retries once after 2-second delay; if still throttled, writes ErrorResult
**Recovery**: User sees "Service busy, please try again" message

### Error Scenario 3: Malformed Bedrock Response

**Condition**: Bedrock returns text that cannot be parsed as valid CarbonResult JSON
**Response**: Lambda attempts JSON extraction with fallback strategies; if all fail, writes ErrorResult
**Recovery**: User sees "Analysis failed, please try again" message

### Error Scenario 4: S3 Permission Error

**Condition**: Lambda lacks permissions to read/write S3 objects
**Response**: Lambda logs error to CloudWatch, returns 500 status
**Recovery**: Requires IAM policy fix by administrator

### Error Scenario 5: Frontend Polling Timeout

**Condition**: Result not available after 60 seconds of polling
**Response**: Frontend stops polling and displays timeout error
**Recovery**: User can click "Retry" to re-upload the file

### Error Scenario 6: Invalid File Type

**Condition**: Uploaded file is binary or not readable as UTF-8 text
**Response**: Lambda writes ErrorResult with message "File must be a text-based source code file"
**Recovery**: User is prompted to upload a valid source code file

## Testing Strategy

### Unit Testing Approach

- Test `validate_carbon_result()` with valid inputs, boundary values, and invalid inputs
- Test `extract_json()` with raw JSON, markdown-wrapped JSON, and malformed text
- Test Lambda handler with mocked S3 and Bedrock clients
- Test error handling paths (file too large, invalid response, throttling)
- Coverage goal: 90%+ line coverage on lambda_function.py

### Property-Based Testing Approach

**Property Test Library**: hypothesis (Python)

- Generate random CarbonResult dicts and verify serialization/deserialization roundtrip
- Generate random strings and verify `extract_json()` either returns valid dict or raises ValueError
- Generate random scores and verify color mapping is consistent and exhaustive
- Fuzz the validation function with arbitrary dicts to ensure no crashes

### Integration Testing Approach

- Deploy to a test S3 bucket and Lambda in us-west-2
- Upload sample source files of varying sizes and languages
- Verify end-to-end flow: upload → Lambda trigger → Bedrock call → result written
- Verify frontend can fetch and render results correctly
- Test CORS configuration allows browser access to S3 objects

## Performance Considerations

- **Lambda Cold Start**: Python 3.12 Lambda cold starts are ~300-500ms; acceptable for this use case since analysis is not real-time
- **Bedrock Latency**: Claude Sonnet typically responds in 3-8 seconds for code analysis; frontend polling at 3s intervals accounts for this
- **File Size Limit**: 100KB cap ensures Bedrock prompt stays within token limits and response time stays reasonable
- **Rate Limiting**: Single-tenant design with < 1 RPS constraint means no concurrent invocation concerns
- **S3 Transfer**: Static assets cached by browser; result JSON is small (< 2KB typically)
- **Polling Efficiency**: 3-second interval balances responsiveness with unnecessary S3 GET requests

## Security Considerations

- **No Sensitive Data**: Constraint explicitly prohibits personal/sensitive data in uploaded code
- **S3 Bucket Policy**: Public read access only for `index.html`, `style.css`, `app.js`, and `results/` prefix; `uploads/` prefix requires authenticated writes
- **CORS Configuration**: S3 bucket CORS allows only GET from the static website origin
- **Lambda IAM**: Least-privilege role with only `s3:GetObject` on `uploads/*`, `s3:PutObject` on `results/*`, and `bedrock:InvokeModel`
- **Input Sanitization**: Code content is passed as-is to Bedrock (no execution); Bedrock handles prompt injection risks
- **No Secrets in Frontend**: All AWS interactions from frontend use public S3 URLs; no API keys exposed
- **Content-Type Validation**: Lambda verifies uploaded content is UTF-8 text before processing

## Dependencies

| Dependency | Purpose | Version |
|------------|---------|---------|
| Python | Lambda runtime | 3.12 |
| boto3 | AWS SDK for S3 and Bedrock | Latest (bundled in Lambda) |
| json | JSON parsing/serialization | stdlib |
| Amazon S3 | File storage and static hosting | N/A (AWS service) |
| AWS Lambda | Serverless compute | N/A (AWS service) |
| Amazon Bedrock | AI model inference | N/A (AWS service) |
| Claude Sonnet | LLM for code analysis | anthropic.claude-sonnet-4-5-20250514 |
