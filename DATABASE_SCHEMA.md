# FROSTLINE — Database Schema (MongoDB)

## Collections & Indexes

1. **`organizations`**
   - `organization_id` (str), `name` (str), `created_at` (datetime)

2. **`users`**
   - `user_id` (str), `name` (str), `email` (unique index), `password_hash` (str), `role` (`Administrator` | `Maintenance Manager` | `Field Technician`), `organization_id` (indexed), `created_at` (datetime)

3. **`equipment`**
   - Unique compound index: `(organization_id, equipment_id)`
   - Indexes: `category`, `status`
   - Fields: `name`, `manufacturer`, `model`, `serial_number`, `installation_date`, `location`, `operating_environment`, `status`, `notes`, `is_synthetic`, `created_at`, `updated_at`

4. **`incidents`**
   - Unique compound index: `(organization_id, incident_id)`
   - Indexes: `(organization_id, equipment_id)`, `status`, `reported_at` (desc)
   - Fields: `reported_symptoms[]`, `description`, `severity`, `fault_category`, `status`, `technician_id`, `technician_name`, `environmental_conditions`, `equipment_operating_state`, `investigation_notes`, `intervention_performed`, `resolution`, `outcome_succeeded`, `verification_status`, `recommendation_accepted`, `technician_feedback`, `hindsight_retained`, `hindsight_document_id`, `is_repeat_incident`, `is_synthetic`, `resolved_at`, `updated_at`

5. **`memory_audit_logs`**
   - Indexes: `(organization_id, timestamp desc)`, `(organization_id, equipment_id)`
   - Tracks every Hindsight `retain` and `recall` call (`bank_id`, `operation`, `success`, `result_count`, `latency_ms`, `error`, `triggered_by`).

6. **`learning_loops`**
   - Index: `(organization_id, incident_id)`
   - Tracks recommendation acceptance, action performed, outcome verification, and Hindsight retention.

7. **`agent_sessions`**
   - Index: `(organization_id, user_id, updated_at desc)`
   - Stores multi-turn agent conversation history and structured responses.
