# Workflow Orchestration Engine Usage Guide

## Overview

The Workflow Orchestration Engine provides a state machine pattern for managing multi-step healthcare workflows with DynamoDB persistence. It supports:

- **State Machine Execution**: Define workflows as a series of steps with transitions
- **State Persistence**: All workflow states are persisted in DynamoDB
- **Human-in-the-Loop Review**: Flag workflows for mandatory human review
- **Care Coordination**: Automated follow-up scheduling and provider coordination
- **Error Handling**: Graceful error handling with recovery mechanisms

## Components

### 1. WorkflowEngine

The main orchestration engine that manages workflow execution.

```python
from src.orchestrator.workflow_engine import WorkflowEngine

# Initialize the engine
engine = WorkflowEngine()
```

### 2. WorkflowDefinition

Defines a workflow with its steps and transitions.

```python
from src.orchestrator.workflow_engine import WorkflowDefinition, WorkflowStep
from src.models.enums import WorkflowType

# Define step handlers
async def step1_handler(context):
    # Process step 1
    return StepResult(success=True, output={"step1_data": "value"})

async def step2_handler(context):
    # Process step 2
    return StepResult(success=True, output={"step2_data": "value"})

# Create workflow definition
workflow_def = WorkflowDefinition(
    workflow_type=WorkflowType.CLINICAL_CONSULTATION,
    initial_step="step1",
    steps={
        "step1": WorkflowStep(
            name="step1",
            handler=step1_handler,
            next_step="step2",
        ),
        "step2": WorkflowStep(
            name="step2",
            handler=step2_handler,
            next_step=None,  # Terminal step
        ),
    },
)

# Register the workflow
engine.register_workflow(workflow_def)
```

### 3. Care Coordination Workflow

Pre-built workflow for automated care coordination.

```python
from src.orchestrator.care_coordination_workflow import create_care_coordination_workflow

# Create care coordination workflow
care_workflow = create_care_coordination_workflow()

# Register with engine
engine.register_workflow(care_workflow.get_workflow_definition())

# Start a care coordination workflow
workflow_id = await engine.start_workflow(
    workflow_type=WorkflowType.CARE_COORDINATION,
    initial_context={
        "clinical_document": clinical_doc.dict(),
        "patient_id": patient.patient_id,
    },
)

# Execute the workflow
final_state = await engine.execute_workflow(workflow_id)
```

## Usage Examples

### Example 1: Starting and Executing a Workflow

```python
from src.orchestrator.workflow_engine import WorkflowEngine
from src.models.enums import WorkflowType

# Initialize engine
engine = WorkflowEngine()

# Register your workflow definition (see above)
engine.register_workflow(workflow_def)

# Start a new workflow
workflow_id = await engine.start_workflow(
    workflow_type=WorkflowType.CLINICAL_CONSULTATION,
    initial_context={
        "patient_id": "pat_123",
        "document_id": "doc_456",
    },
)

# Execute workflow to completion
final_state = await engine.execute_workflow(workflow_id)

print(f"Workflow status: {final_state.status}")
print(f"Workflow output: {final_state.context}")
```

### Example 2: Step-by-Step Execution

```python
# Start workflow
workflow_id = await engine.start_workflow(
    workflow_type=WorkflowType.CLINICAL_CONSULTATION,
    initial_context={"patient_id": "pat_123"},
)

# Execute steps one at a time
while True:
    # Get current state
    state = await engine.get_workflow_state(workflow_id)
    
    if state.status in [WorkflowStatus.COMPLETED, WorkflowStatus.FAILED]:
        break
    
    # Execute next step
    result = await engine.execute_step(workflow_id)
    
    if not result.success:
        print(f"Step failed: {result.error}")
        break
    
    print(f"Step completed: {result.output}")
```

### Example 3: Human-in-the-Loop Review

```python
from src.utils.human_review import detect_and_flag_for_review

# Detect discrepancies in clinical document
review_flag = detect_and_flag_for_review(
    clinical_doc=clinical_doc,
    patient=patient,
    health_records=health_records,
)

if review_flag:
    # Flag workflow for human review
    await engine.dynamodb.update_workflow(
        workflow_id=workflow_id,
        status=WorkflowStatus.PENDING_HUMAN_REVIEW,
        context={
            **context,
            "review_flag": review_flag.to_dict(),
        },
    )
    
    # Later, after human review...
    await engine.handle_human_review(
        workflow_id=workflow_id,
        review_approved=True,
        review_notes="Reviewed and approved",
    )
```

### Example 4: Care Coordination with Follow-ups

```python
from src.orchestrator.care_coordination_workflow import create_care_coordination_workflow
from src.models.enums import WorkflowType

# Create and register care coordination workflow
care_workflow = create_care_coordination_workflow()
engine.register_workflow(care_workflow.get_workflow_definition())

# Start care coordination after clinical consultation
workflow_id = await engine.start_workflow(
    workflow_type=WorkflowType.CARE_COORDINATION,
    initial_context={
        "clinical_document": {
            "document_id": "doc_123",
            "patient_id": "pat_456",
            "treatment_plan": "Follow-up in 2 weeks. Lab tests required.",
            "diagnosis": ["Hypertension"],
            "medications": [
                {"name": "Lisinopril", "dosage": "10mg", "frequency": "daily"}
            ],
        },
    },
)

# Execute workflow
final_state = await engine.execute_workflow(workflow_id)

# Extract follow-up tasks
follow_ups = final_state.context.get("scheduled_follow_ups", [])
for follow_up in follow_ups:
    print(f"Task: {follow_up['task_type']}")
    print(f"Scheduled: {follow_up['scheduled_date']}")
    print(f"Assigned to: {follow_up['assigned_to']}")
```

## Workflow State Management

### Workflow States

- **INITIATED**: Workflow has been created but not started
- **IN_PROGRESS**: Workflow is actively executing
- **PENDING_HUMAN_REVIEW**: Workflow requires human review before continuing
- **COMPLETED**: Workflow finished successfully
- **FAILED**: Workflow encountered an error

### State Transitions

```python
# Get workflow state
state = await engine.get_workflow_state(workflow_id)

# List all workflows by status
in_progress = await engine.list_workflows(
    status=WorkflowStatus.IN_PROGRESS,
    limit=50,
)

# Update workflow state manually (if needed)
await engine.dynamodb.update_workflow(
    workflow_id=workflow_id,
    status=WorkflowStatus.PENDING_HUMAN_REVIEW,
    context={"review_reason": "Data discrepancy detected"},
)
```

## Human Review Detection

The `HumanReviewDetector` automatically identifies issues requiring human oversight:

```python
from src.utils.human_review import HumanReviewDetector

detector = HumanReviewDetector()

# Detect discrepancies
discrepancies = detector.detect_discrepancies(
    clinical_doc=clinical_doc,
    patient=patient,
    health_records=health_records,
)

# Check if review is needed
should_flag, priority = detector.should_flag_for_review(discrepancies)

if should_flag:
    # Create review flag
    review_flag = detector.create_review_flag(
        clinical_doc=clinical_doc,
        discrepancies=discrepancies,
        patient=patient,
    )
    
    print(f"Review required: {review_flag.flag_reason}")
    print(f"Priority: {review_flag.priority}")
    print(f"Discrepancies: {len(review_flag.discrepancies)}")
```

### Discrepancy Types

The detector checks for:

- **Missing Critical Data**: Empty or incomplete required fields
- **Inconsistent Diagnosis**: Diagnosis doesn't match symptoms
- **Medication Conflicts**: Duplicate or conflicting medications
- **ICD-10 Code Mismatch**: Missing or inconsistent diagnostic codes
- **Treatment Plan Incomplete**: Vague or incomplete treatment plans
- **Transcription Quality**: Poor quality transcripts with many unclear sections

## Care Coordination Features

### Automatic Follow-up Scheduling

The care coordination workflow automatically:

1. **Analyzes Treatment Plans**: Extracts follow-up requirements from clinical notes
2. **Schedules Follow-ups**: Creates tasks with appropriate timelines
3. **Assigns Tasks**: Routes tasks to appropriate healthcare providers
4. **Notifies Providers**: Sends notifications to care team members

### Follow-up Types

- **Follow-up Appointments**: Regular check-ins based on treatment plan
- **Lab Tests**: Scheduled laboratory work
- **Imaging**: X-rays, MRIs, CT scans
- **Specialist Referrals**: Consultations with specialists
- **Medication Reviews**: Periodic medication effectiveness reviews
- **Chronic Care Monitoring**: Regular monitoring for chronic conditions

## Error Handling

### Step Error Handlers

```python
async def error_handler(context, exception):
    # Log error
    logger.error(f"Step failed: {exception}")
    
    # Return recovery result
    return StepResult(
        success=True,
        output={"recovered": True, "error": str(exception)},
        next_step="recovery_step",
    )

# Add error handler to step
step = WorkflowStep(
    name="risky_step",
    handler=risky_handler,
    next_step="next_step",
    error_handler=error_handler,
)
```

### Workflow Recovery

```python
# Get failed workflow
state = await engine.get_workflow_state(workflow_id)

if state.status == WorkflowStatus.FAILED:
    # Analyze error
    print(f"Error: {state.error_message}")
    
    # Option 1: Restart from beginning
    new_workflow_id = await engine.start_workflow(
        workflow_type=state.workflow_type,
        initial_context=state.context,
    )
    
    # Option 2: Manual intervention and resume
    await engine.dynamodb.update_workflow(
        workflow_id=workflow_id,
        status=WorkflowStatus.IN_PROGRESS,
        error_message=None,
    )
```

## Best Practices

1. **Keep Steps Atomic**: Each step should perform a single, well-defined task
2. **Use Context Wisely**: Store only necessary data in workflow context
3. **Handle Errors Gracefully**: Implement error handlers for critical steps
4. **Flag for Review**: When in doubt, flag for human review
5. **Monitor Workflows**: Regularly check for stuck or failed workflows
6. **Set Timeouts**: Implement timeouts for long-running steps
7. **Log Extensively**: Log all state transitions and errors

## Integration with API

The workflow engine integrates with the FastAPI endpoints:

```python
# In your API endpoint
from src.orchestrator.workflow_engine import WorkflowEngine
from src.orchestrator.care_coordination_workflow import create_care_coordination_workflow

@router.post("/consultations/{consultation_id}/coordinate-care")
async def coordinate_care(consultation_id: str):
    # Get clinical document
    clinical_doc = await get_clinical_document(consultation_id)
    
    # Initialize workflow engine
    engine = WorkflowEngine()
    care_workflow = create_care_coordination_workflow()
    engine.register_workflow(care_workflow.get_workflow_definition())
    
    # Start care coordination
    workflow_id = await engine.start_workflow(
        workflow_type=WorkflowType.CARE_COORDINATION,
        initial_context={
            "clinical_document": clinical_doc.dict(),
        },
    )
    
    # Execute workflow
    final_state = await engine.execute_workflow(workflow_id)
    
    return {
        "workflow_id": workflow_id,
        "status": final_state.status.value,
        "follow_ups": final_state.context.get("scheduled_follow_ups", []),
        "notifications": final_state.context.get("notifications_sent", []),
    }
```

## Monitoring and Debugging

### List Active Workflows

```python
# Get all in-progress workflows
active = await engine.list_workflows(
    status=WorkflowStatus.IN_PROGRESS,
    limit=100,
)

for workflow in active:
    print(f"Workflow: {workflow.workflow_id}")
    print(f"Type: {workflow.workflow_type.value}")
    print(f"Current step: {workflow.current_step}")
    print(f"Started: {workflow.created_at}")
```

### Debug Workflow State

```python
# Get detailed workflow state
state = await engine.get_workflow_state(workflow_id)

print(f"Status: {state.status.value}")
print(f"Current step: {state.current_step}")
print(f"Context: {json.dumps(state.context, indent=2)}")
print(f"Created: {state.created_at}")
print(f"Updated: {state.updated_at}")

if state.error_message:
    print(f"Error: {state.error_message}")
```

## Testing

See `tests/unit/test_workflow_engine.py` for comprehensive test examples.

```python
# Example test
@pytest.mark.asyncio
async def test_workflow_execution():
    engine = WorkflowEngine(dynamodb_service=mock_dynamodb)
    engine.register_workflow(test_workflow_def)
    
    workflow_id = await engine.start_workflow(
        workflow_type=WorkflowType.CLINICAL_CONSULTATION,
        initial_context={"test": "data"},
    )
    
    result = await engine.execute_step(workflow_id)
    assert result.success is True
```

## Conclusion

The Workflow Orchestration Engine provides a robust foundation for managing complex healthcare workflows with state persistence, error handling, and human oversight. Use it to automate care coordination, clinical consultations, and prior authorization processes while maintaining compliance and quality standards.
