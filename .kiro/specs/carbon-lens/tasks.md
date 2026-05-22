# Implementation Plan: CarbonLens

## Overview

Implement CarbonLens as a serverless web application using S3 for static hosting and file storage, AWS Lambda (Python 3.12) for processing, and Amazon Bedrock (Claude Sonnet) for AI-powered carbon footprint analysis. The implementation follows an incremental approach: core data models and validation first, then Lambda processing logic, then the static frontend, and finally integration wiring.

## Tasks

- [ ] 1. Set up project structure and core data models
  - [ ] 1.1 Create project directory structure and core data model files
    - Create `lambda/` directory for Lambda function code
    - Create `frontend/` directory for static web assets
    - Create `tests/` directory for unit and property tests
    - Create `lambda/models.py` with `CarbonResult` dataclass including `to_json()` and `from_json()` methods
    - Create `lambda/models.py` with `ErrorResult` dataclass including `to_json()` method with ISO 8601 timestamp
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 6.4, 11.1, 11.2, 11.3, 11.4, 11.5_

  - [ ] 1.2 Implement the CarbonResult validation function
    - Create `lambda/validator.py` with `validate_carbon_result(result: dict) -> bool`
    - Validate `carbon_score` is int in [0, 100]
    - Validate `main_issues` is list of exactly 3 non-empty strings
    - Validate `estimated_co2` is a non-empty string
    - Validate `quick_wins` is list of exactly 2 non-empty strings
    - Return False without mutation for any invalid input
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6_

  - [ ]* 1.3 Write property test for CarbonResult validation
    - **Property 1: CarbonResult Validation Correctness**
    - Use `hypothesis` to generate valid and invalid dicts
    - Verify validator returns True only when all constraints are met
    - Verify validator never mutates input
    - **Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5, 5.6**

  - [ ]* 1.4 Write property test for CarbonResult serialization round-trip
    - **Property 5: CarbonResult Serialization Round-Trip**
    - Use `hypothesis` to generate valid CarbonResult objects
    - Verify `from_json(to_json(result))` produces equivalent object
    - **Validates: Requirements 11.1, 11.2, 11.3**

- [ ] 2. Implement JSON extraction and Bedrock integration
  - [ ] 2.1 Implement the JSON extraction module
    - Create `lambda/json_extractor.py` with `extract_json(text: str) -> dict`
    - Implement direct JSON parse attempt
    - Implement markdown code block with `json` tag extraction
    - Implement plain markdown code block extraction
    - Implement outermost curly brace extraction
    - Raise `ValueError` if no valid JSON object can be extracted
    - Raise `ValueError` if extracted JSON is not a dict (e.g., array, string, number)
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6_

  - [ ]* 2.2 Write property test for JSON extraction round-trip
    - **Property 2: JSON Extraction Round-Trip**
    - Use `hypothesis` to generate valid JSON dicts
    - Wrap in various formats (raw, markdown json block, plain block, embedded text)
    - Verify extraction produces equivalent dict
    - **Validates: Requirements 4.1, 4.2, 4.3, 4.4**

  - [ ]* 2.3 Write property test for JSON extraction error on invalid input
    - **Property 3: JSON Extraction Error on Invalid Input**
    - Use `hypothesis` to generate strings without valid JSON objects
    - Verify `extract_json` raises `ValueError`
    - **Validates: Requirements 4.5**

  - [ ] 2.4 Implement the Bedrock client module
    - Create `lambda/bedrock_client.py` with `invoke_bedrock_analysis(code: str) -> dict`
    - Construct the carbon analysis prompt
    - Build Bedrock request body with `anthropic_version`, `max_tokens=1024`, and messages
    - Use model ID `anthropic.claude-sonnet-4-5-20250514`
    - Call `extract_json()` on response text
    - Implement retry logic for `ThrottlingException` (1 retry after 2s delay)
    - Raise appropriate errors for non-throttling failures
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7_

- [ ] 3. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 4. Implement Lambda handler
  - [ ] 4.1 Implement the main Lambda handler function
    - Create `lambda/lambda_function.py` with `lambda_handler(event, context) -> dict`
    - Parse S3 event notification to extract bucket name and object key
    - Validate key starts with `uploads/` and extract filename
    - Read uploaded file from S3 using boto3
    - Validate file size (non-empty, ≤ 102,400 bytes) and UTF-8 encoding
    - Call `invoke_bedrock_analysis()` with file content
    - Call `validate_carbon_result()` on the response
    - Write valid CarbonResult JSON to `results/{filename}_result.json`
    - On any error, write ErrorResult JSON to `results/{filename}_result.json`
    - Set Content-Type to `application/json` for all result writes
    - Ensure no source code content leaks into results
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 6.1, 6.2, 6.3, 6.4, 10.5_

  - [ ]* 4.2 Write property test for file size validation
    - **Property 8: File Size Validation**
    - Use `hypothesis` to generate byte strings of various sizes
    - Verify files > 102,400 bytes are rejected with ErrorResult
    - Verify empty files are rejected with ErrorResult
    - Verify valid files (1 to 102,400 bytes, valid UTF-8) are accepted
    - **Validates: Requirements 2.3, 2.4**

  - [ ]* 4.3 Write property test for error containment
    - **Property 7: Error Containment**
    - Simulate various error conditions in Lambda processing
    - Verify ErrorResult is always written with `error=True`, human-readable `message`, and ISO 8601 `timestamp`
    - **Validates: Requirements 6.2, 6.4**

  - [ ]* 4.4 Write property test for no data leakage
    - **Property 6: No Data Leakage**
    - Use `hypothesis` to generate source code strings
    - Process through Lambda (mocked Bedrock)
    - Verify the output CarbonResult/ErrorResult does not contain the original source code
    - **Validates: Requirements 10.4**

  - [ ]* 4.5 Write unit tests for Lambda handler
    - Test successful analysis flow with mocked S3 and Bedrock
    - Test file too large error path
    - Test empty file error path
    - Test invalid UTF-8 error path
    - Test Bedrock throttling with retry
    - Test malformed Bedrock response error path
    - _Requirements: 2.3, 2.4, 2.5, 2.6, 3.4, 3.5, 3.6, 3.7_

- [ ] 5. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 6. Implement static frontend
  - [ ] 6.1 Create the HTML structure and CSS styles
    - Create `frontend/index.html` with file upload form, progress spinner, result dashboard, and error display sections
    - Create `frontend/style.css` with styles for circular score indicator (green/orange/red), issues list, CO2 estimate display, quick wins cards, and responsive layout
    - Include accessibility attributes (ARIA labels, semantic HTML)
    - _Requirements: 1.1, 1.2, 1.6, 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7_

  - [ ] 6.2 Implement frontend JavaScript application logic
    - Create `frontend/app.js` with file upload, polling, and rendering logic
    - Implement `uploadFile()`: validate file selection and size (< 100KB), PUT to S3 `uploads/` prefix
    - Implement `pollResult(filename)`: GET `results/{filename}_result.json` every 3s, max 20 attempts
    - Implement `renderDashboard(result)`: display score with color coding, issues list, CO2 estimate, quick wins cards
    - Implement `showError(message)`: display error message, hide spinner, show retry/upload options
    - Implement color mapping: green (score < 40), orange (40-70), red (> 70)
    - Handle network errors during polling (count toward max attempts, continue)
    - Handle timeout (display timeout message with retry option)
    - Handle ErrorResult responses (display message, offer "Upload New File")
    - Render complete dashboard within 1 second of receiving result
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.7, 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7, 8.8, 9.1, 9.2, 9.3, 9.4_

  - [ ]* 6.3 Write property test for color mapping consistency
    - **Property 4: Color Mapping Consistency**
    - Use a JavaScript test framework or Python to test the color mapping function
    - Generate scores in [0, 100] and verify exactly one color is assigned
    - Verify green for < 40, orange for 40-70, red for > 70
    - Verify mapping is exhaustive and mutually exclusive
    - **Validates: Requirements 8.2, 8.3, 8.4**

- [ ] 7. Implement S3 bucket configuration and IAM setup
  - [ ] 7.1 Create S3 bucket configuration and CORS policy
    - Create deployment configuration (e.g., `infrastructure/s3-config.json` or CloudFormation/SAM template)
    - Configure S3 static website hosting with `index.html` as index document
    - Configure bucket policy: public read for `index.html`, `style.css`, `app.js`, and `results/*`; deny public read for `uploads/`
    - Allow unauthenticated PUT to `uploads/` prefix
    - Configure CORS to allow GET and PUT from the static website origin
    - _Requirements: 10.1, 10.2, 10.4, 10.6_

  - [ ] 7.2 Create Lambda IAM role and deployment configuration
    - Create IAM role configuration with least-privilege permissions
    - Grant `s3:GetObject` on `uploads/*` prefix only
    - Grant `s3:PutObject` on `results/*` prefix only
    - Grant `bedrock:InvokeModel` permission
    - Configure Lambda with Python 3.12 runtime
    - Set S3 event notification trigger for `uploads/` prefix ObjectCreated:Put events
    - _Requirements: 10.3, 2.1_

- [ ] 8. Integration wiring and final assembly
  - [ ] 8.1 Wire frontend to use correct S3 bucket URL and finalize deployment artifacts
    - Update `frontend/app.js` with the target S3 bucket URL for uploads and result polling
    - Ensure frontend does not contain any AWS API keys or secrets
    - Create a deployment script or README with steps to deploy frontend assets and Lambda
    - Verify S3 bucket structure matches design: `index.html`, `style.css`, `app.js` at root; `uploads/` and `results/` prefixes
    - _Requirements: 10.4, 10.1_

  - [ ]* 8.2 Write integration tests for end-to-end flow
    - Test upload → Lambda trigger → Bedrock call → result written (with mocked Bedrock)
    - Test frontend can fetch and parse result JSON
    - Test CORS headers are correctly set
    - Test error flow end-to-end
    - _Requirements: 1.1, 2.1, 6.1, 7.4_

- [ ] 9. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties from the design document
- Unit tests validate specific examples and edge cases
- The Lambda function uses Python 3.12 with boto3 (bundled in Lambda runtime)
- Frontend is vanilla HTML/CSS/JavaScript with no build step required
- Property-based tests use the `hypothesis` library for Python components

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1"] },
    { "id": 1, "tasks": ["1.2", "1.4"] },
    { "id": 2, "tasks": ["1.3", "2.1"] },
    { "id": 3, "tasks": ["2.2", "2.3", "2.4"] },
    { "id": 4, "tasks": ["4.1"] },
    { "id": 5, "tasks": ["4.2", "4.3", "4.4", "4.5"] },
    { "id": 6, "tasks": ["6.1", "7.1", "7.2"] },
    { "id": 7, "tasks": ["6.2"] },
    { "id": 8, "tasks": ["6.3", "8.1"] },
    { "id": 9, "tasks": ["8.2"] }
  ]
}
```
