# Requirements Document

## Introduction

CarbonLens is a serverless web application that analyzes the carbon footprint of source code files using AI. Users upload source code through a static frontend hosted on Amazon S3, which triggers an AWS Lambda function that invokes Amazon Bedrock (Claude Sonnet) to produce a structured carbon analysis report. The frontend polls for results and displays them in a visual dashboard with color-coded scoring.

## Glossary

- **Frontend**: The static HTML/CSS/JavaScript application hosted on Amazon S3 that provides the user interface for file upload and result visualization
- **Lambda_Function**: The AWS Lambda function (Python 3.12) that orchestrates the analysis pipeline
- **Bedrock_Client**: The integration layer that invokes Amazon Bedrock (Claude Sonnet) for AI-powered code analysis
- **CarbonResult**: A structured JSON object containing carbon_score, main_issues, estimated_co2, and quick_wins fields
- **ErrorResult**: A structured JSON object containing error flag, message, and timestamp fields indicating a processing failure
- **S3_Bucket**: The Amazon S3 bucket that stores static assets, uploaded files, and analysis results
- **Validator**: The component responsible for verifying CarbonResult structure and field constraints
- **JSON_Extractor**: The component responsible for extracting valid JSON from Bedrock response text

## Requirements

### Requirement 1: File Upload

**User Story:** As a developer, I want to upload my source code file through the web interface, so that I can get a carbon footprint analysis of my code.

#### Acceptance Criteria

1. WHEN a user selects a file and submits it, THE Frontend SHALL upload the file to the S3_Bucket under the `uploads/` prefix
2. WHEN a file upload to the S3_Bucket completes successfully, THE Frontend SHALL display an "Analyzing..." progress spinner to indicate that processing has begun
3. THE Frontend SHALL accept files that are decodable as UTF-8 text for upload
4. IF a user attempts to upload a file larger than 100KB, THEN THE Frontend SHALL reject the upload and display a size limit error message indicating the 100KB maximum
5. IF the file upload to the S3_Bucket fails due to a network or service error, THEN THE Frontend SHALL display an error message indicating the upload failed and allow the user to retry
6. IF a user submits the upload form without selecting a file, THEN THE Frontend SHALL display an error message indicating that a file must be selected

### Requirement 2: Lambda Trigger and File Processing

**User Story:** As a system operator, I want the Lambda function to automatically process uploaded files, so that analysis happens without manual intervention.

#### Acceptance Criteria

1. WHEN a file is created in the `uploads/` prefix of the S3_Bucket, THE Lambda_Function SHALL be triggered via S3 event notification
2. WHEN triggered, THE Lambda_Function SHALL read the uploaded file content from the S3_Bucket
3. WHEN the uploaded file content is read, THE Lambda_Function SHALL validate the file size first and then validate UTF-8 encoding, confirming the file is non-empty and does not exceed 102,400 bytes
4. IF the uploaded file exceeds 102,400 bytes, THEN THE Lambda_Function SHALL write an ErrorResult to `results/{filename}_result.json` in the S3_Bucket with the message "File exceeds maximum size of 100KB"
5. IF the uploaded file is empty (0 bytes), THEN THE Lambda_Function SHALL write an ErrorResult to `results/{filename}_result.json` in the S3_Bucket with the message "File is empty"
6. IF the uploaded file is not valid UTF-8 text, THEN THE Lambda_Function SHALL write an ErrorResult to `results/{filename}_result.json` in the S3_Bucket with the message "File must be a text-based source code file"

### Requirement 3: Bedrock AI Analysis

**User Story:** As a developer, I want my code analyzed by AI for energy efficiency, so that I can understand the carbon impact of my coding patterns.

#### Acceptance Criteria

1. WHEN the Lambda_Function has validated the uploaded file, THE Bedrock_Client SHALL invoke Amazon Bedrock with the source code and a prompt that requests a JSON response containing carbon_score, main_issues, estimated_co2, and quick_wins fields
2. THE Bedrock_Client SHALL use the model identifier "anthropic.claude-sonnet-4-5-20250514" for all invocations
3. THE Bedrock_Client SHALL set max_tokens to 1024 for each invocation
4. IF Amazon Bedrock returns a ThrottlingException, THEN THE Bedrock_Client SHALL retry once after a 2-second delay
5. IF the retry also fails with a ThrottlingException, THEN THE Lambda_Function SHALL write an ErrorResult with the message "Service busy, please try again"
6. IF Amazon Bedrock returns a non-throttling error, THEN THE Lambda_Function SHALL write an ErrorResult with a message indicating the nature of the failure
7. IF the Bedrock response cannot be parsed into a valid CarbonResult after JSON extraction and validation, THEN THE Lambda_Function SHALL write an ErrorResult with the message "Analysis failed, please try again"

### Requirement 4: JSON Extraction from Bedrock Response

**User Story:** As a system operator, I want robust JSON extraction from AI responses, so that the system handles varied response formats reliably.

#### Acceptance Criteria

1. WHEN the Bedrock response text is itself a valid JSON object, THE JSON_Extractor SHALL parse it directly and return the resulting dict
2. WHEN direct parsing fails and the Bedrock response contains a markdown code block with the "json" language tag, THE JSON_Extractor SHALL extract the content between the code fences and parse it as JSON
3. WHEN direct parsing and json-tagged code block extraction both fail and the Bedrock response contains a plain markdown code block, THE JSON_Extractor SHALL extract the content between the code fences and parse it as JSON
4. WHEN all code block strategies fail and the Bedrock response contains a JSON object embedded in surrounding text, THE JSON_Extractor SHALL locate the outermost curly braces, extract the content between them, and parse it as JSON
5. IF none of the extraction strategies (direct parse, json-tagged code block, plain code block, outermost brace extraction) produce a valid JSON object, THEN THE JSON_Extractor SHALL raise a ValueError
6. THE JSON_Extractor SHALL return only JSON objects (dictionaries); IF the extracted JSON is a valid JSON value but not an object (e.g., an array, string, or number), THEN THE JSON_Extractor SHALL raise a ValueError

### Requirement 5: CarbonResult Validation

**User Story:** As a developer, I want the analysis results to follow a consistent structure, so that the frontend can reliably display them.

#### Acceptance Criteria

1. THE Validator SHALL verify that carbon_score is an integer in the range 0 to 100 inclusive
2. THE Validator SHALL verify that main_issues is a list containing exactly 3 strings, each with at least 1 non-whitespace character
3. THE Validator SHALL verify that estimated_co2 is a string with at least 1 non-whitespace character
4. THE Validator SHALL verify that quick_wins is a list containing exactly 2 strings, each with at least 1 non-whitespace character
5. WHEN all four fields pass validation, THE Validator SHALL return true
6. IF the input is not a dictionary or any required field is missing or fails its type or constraint check, THEN THE Validator SHALL return false without mutating the input

### Requirement 6: Result Storage

**User Story:** As a developer, I want analysis results stored in a predictable location, so that the frontend can retrieve them by filename.

#### Acceptance Criteria

1. WHEN analysis completes successfully, THE Lambda_Function SHALL write the CarbonResult as JSON to `results/{filename}_result.json` in the S3_Bucket
2. WHEN analysis fails at any stage after the filename has been extracted from the S3 event, THE Lambda_Function SHALL write an ErrorResult as JSON to `results/{filename}_result.json` in the S3_Bucket
3. THE Lambda_Function SHALL set the Content-Type header to "application/json" for all result files written to S3
4. THE ErrorResult SHALL contain an `error` field set to true, a `message` field with a human-readable description (maximum 256 characters), and a `timestamp` field in ISO 8601 format with UTC timezone

### Requirement 7: Frontend Polling and Result Retrieval

**User Story:** As a developer, I want the frontend to automatically check for results, so that I see my analysis without manually refreshing.

#### Acceptance Criteria

1. WHEN a file has been uploaded successfully to the S3_Bucket, THE Frontend SHALL poll the `results/{filename}_result.json` path every 3 seconds using an HTTP GET request
2. THE Frontend SHALL make a maximum of 20 polling attempts (60 seconds total)
3. WHILE polling is in progress and the polling response returns HTTP 404, THE Frontend SHALL display an "Analyzing..." spinner to the user
4. WHEN a polling response with HTTP 200 is received containing a CarbonResult (no `error` field set to true), THE Frontend SHALL stop polling and render the result dashboard
5. IF 20 polling attempts complete without receiving an HTTP 200 response, THEN THE Frontend SHALL stop polling and display a timeout error message
6. WHEN a polling response with HTTP 200 is received containing an ErrorResult (`error` field set to true), THE Frontend SHALL stop polling and delegate to error display handling
7. IF a polling request fails due to a network error or returns an HTTP status other than 200 or 404, THEN THE Frontend SHALL count the attempt toward the maximum of 20 and continue polling on the next interval

### Requirement 8: Result Dashboard Visualization

**User Story:** As a developer, I want to see my carbon analysis in a clear visual format, so that I can quickly understand my code's energy impact.

#### Acceptance Criteria

1. WHEN a CarbonResult is received, THE Frontend SHALL display the carbon_score numeric value (0-100) inside a circular score indicator
2. WHEN the carbon_score is less than 40, THE Frontend SHALL render the score indicator in green
3. WHEN the carbon_score is between 40 and 70 inclusive, THE Frontend SHALL render the score indicator in orange
4. WHEN the carbon_score is greater than 70, THE Frontend SHALL render the score indicator in red
5. WHEN a CarbonResult is received, THE Frontend SHALL display all 3 main_issues as a numbered or bulleted list where each item shows the full issue text
6. WHEN a CarbonResult is received, THE Frontend SHALL display the estimated_co2 value as text with a visible label identifying it as a CO2 estimate
7. WHEN a CarbonResult is received, THE Frontend SHALL display all 2 quick_wins as individual recommendation cards each showing the full recommendation text
8. WHEN a CarbonResult is received, THE Frontend SHALL render the complete dashboard (score indicator, main issues list, CO2 estimate, and quick wins cards) within 1 second of receiving the result

### Requirement 9: Error Display

**User Story:** As a developer, I want clear error messages when analysis fails, so that I know what went wrong and how to fix it.

#### Acceptance Criteria

1. WHEN an ErrorResult is received during polling, THE Frontend SHALL display the content of the ErrorResult `message` field to the user and hide the result dashboard
2. WHEN a timeout error occurs, THE Frontend SHALL display a timeout error message and offer a "Retry" option that resets the interface to the upload state, allowing the user to submit a file again
3. WHEN an error is displayed, THE Frontend SHALL hide the progress spinner
4. WHEN an ErrorResult is received that is not a timeout error, THE Frontend SHALL offer a "Upload New File" option that resets the interface to the upload state

### Requirement 10: Security and Access Control

**User Story:** As a system operator, I want proper access controls on the S3 bucket, so that the system is secure while remaining functional.

#### Acceptance Criteria

1. THE S3_Bucket SHALL allow unauthenticated read access only to `index.html`, `style.css`, `app.js`, and the `results/` prefix, and SHALL deny unauthenticated read access to the `uploads/` prefix
2. THE S3_Bucket SHALL allow unauthenticated PUT access to the `uploads/` prefix so that the Frontend can upload files without credentials
3. THE Lambda_Function SHALL operate with an IAM role granting only `s3:GetObject` on the `uploads/*` prefix, `s3:PutObject` on the `results/*` prefix, and `bedrock:InvokeModel`
4. THE Frontend SHALL not contain or expose any AWS API keys, secret access keys, or session tokens in its source code or network requests
5. THE Lambda_Function SHALL not include original source code content in any CarbonResult or ErrorResult written to S3
6. THE S3_Bucket SHALL have a CORS configuration that allows GET and PUT requests from the static website origin

### Requirement 11: CarbonResult Serialization

**User Story:** As a developer, I want CarbonResult objects to serialize and deserialize reliably, so that data integrity is maintained between Lambda and the frontend.

#### Acceptance Criteria

1. THE CarbonResult `to_json()` method SHALL return a valid JSON string containing all four fields: `carbon_score`, `main_issues`, `estimated_co2`, and `quick_wins`
2. THE CarbonResult `from_json()` class method SHALL accept a valid JSON string containing all four CarbonResult fields and return a CarbonResult object with matching field values
3. WHEN a CarbonResult is serialized via `to_json()` and then deserialized via `from_json()`, THE resulting object SHALL have a `carbon_score` equal to the original, a `main_issues` list with the same elements in the same order, an `estimated_co2` equal to the original, and a `quick_wins` list with the same elements in the same order
4. IF `from_json()` receives a string that is not valid JSON, THEN THE CarbonResult SHALL raise a ValueError
5. IF `from_json()` receives a JSON string that does not contain all four required fields (`carbon_score`, `main_issues`, `estimated_co2`, `quick_wins`), THEN THE CarbonResult SHALL raise a ValueError
