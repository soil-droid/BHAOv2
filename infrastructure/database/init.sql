-- Database Initialization Script for BharatHealth Orchestrator
-- This script creates the PostgreSQL database schema

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create patients table
CREATE TABLE IF NOT EXISTS patients (
    patient_id VARCHAR(50) PRIMARY KEY,
    abha_id VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    date_of_birth DATE NOT NULL,
    gender CHAR(1),
    phone VARCHAR(15),
    email VARCHAR(255),
    preferred_language VARCHAR(10) DEFAULT 'en-IN',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_gender CHECK (gender IN ('M', 'F', 'O')),
    CONSTRAINT chk_abha_id_format CHECK (abha_id ~ '^\d{2}-\d{4}-\d{4}-\d{4}$')
);

-- Create index on ABHA ID for fast lookups
CREATE INDEX IF NOT EXISTS idx_patients_abha_id ON patients(abha_id);

-- Create clinical documents table
CREATE TABLE IF NOT EXISTS clinical_documents (
    document_id VARCHAR(50) PRIMARY KEY,
    patient_id VARCHAR(50) NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
    session_id VARCHAR(50) NOT NULL,
    transcript TEXT,
    clinical_summary TEXT,
    symptoms JSONB,
    diagnosis JSONB,
    treatment_plan TEXT,
    medications JSONB,
    icd10_codes JSONB,
    language VARCHAR(10) DEFAULT 'en-IN',
    reviewed_by VARCHAR(50),
    review_status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_review_status CHECK (review_status IN ('pending', 'approved', 'rejected', 'needs_review'))
);

-- Create indexes for clinical documents
CREATE INDEX IF NOT EXISTS idx_clinical_docs_patient_id ON clinical_documents(patient_id);
CREATE INDEX IF NOT EXISTS idx_clinical_docs_session_id ON clinical_documents(session_id);
CREATE INDEX IF NOT EXISTS idx_clinical_docs_review_status ON clinical_documents(review_status);
CREATE INDEX IF NOT EXISTS idx_clinical_docs_created_at ON clinical_documents(created_at DESC);

-- Create prior authorizations table
CREATE TABLE IF NOT EXISTS prior_authorizations (
    authorization_id VARCHAR(50) PRIMARY KEY,
    patient_id VARCHAR(50) NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
    procedure_code VARCHAR(20),
    procedure_name VARCHAR(255),
    icd10_codes JSONB,
    clinical_justification TEXT,
    payer_id VARCHAR(50),
    status VARCHAR(20) DEFAULT 'pending',
    submitted_at TIMESTAMP,
    approved_at TIMESTAMP,
    denial_reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_auth_status CHECK (status IN ('pending', 'submitted', 'approved', 'denied', 'cancelled'))
);

-- Create indexes for prior authorizations
CREATE INDEX IF NOT EXISTS idx_prior_auth_patient_id ON prior_authorizations(patient_id);
CREATE INDEX IF NOT EXISTS idx_prior_auth_status ON prior_authorizations(status);
CREATE INDEX IF NOT EXISTS idx_prior_auth_payer_id ON prior_authorizations(payer_id);
CREATE INDEX IF NOT EXISTS idx_prior_auth_created_at ON prior_authorizations(created_at DESC);

-- Create consent artifacts table
CREATE TABLE IF NOT EXISTS consent_artifacts (
    consent_id VARCHAR(50) PRIMARY KEY,
    abha_id VARCHAR(20) NOT NULL,
    purpose VARCHAR(100),
    hip_ids JSONB,
    date_range_from DATE,
    date_range_to DATE,
    expiry TIMESTAMP,
    status VARCHAR(20) DEFAULT 'requested',
    granted_at TIMESTAMP,
    revoked_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_consent_status CHECK (status IN ('requested', 'granted', 'denied', 'revoked', 'expired'))
);

-- Create indexes for consent artifacts
CREATE INDEX IF NOT EXISTS idx_consent_abha_id ON consent_artifacts(abha_id);
CREATE INDEX IF NOT EXISTS idx_consent_status ON consent_artifacts(status);
CREATE INDEX IF NOT EXISTS idx_consent_expiry ON consent_artifacts(expiry);

-- Create audit logs table
CREATE TABLE IF NOT EXISTS audit_logs (
    log_id SERIAL PRIMARY KEY,
    user_id VARCHAR(50),
    patient_id VARCHAR(50),
    action VARCHAR(50) NOT NULL,
    data_type VARCHAR(50),
    consent_id VARCHAR(50),
    ip_address INET,
    user_agent TEXT,
    request_id VARCHAR(100),
    details JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for audit logs
CREATE INDEX IF NOT EXISTS idx_audit_user_id ON audit_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_patient_id ON audit_logs(patient_id);
CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_logs(action);
CREATE INDEX IF NOT EXISTS idx_audit_created_at ON audit_logs(created_at DESC);

-- Create care contexts table (for ABDM HIP integration)
CREATE TABLE IF NOT EXISTS care_contexts (
    care_context_id VARCHAR(50) PRIMARY KEY,
    patient_id VARCHAR(50) NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
    abha_id VARCHAR(20) NOT NULL,
    display_name VARCHAR(255) NOT NULL,
    reference_number VARCHAR(100),
    care_context_type VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for care contexts
CREATE INDEX IF NOT EXISTS idx_care_contexts_patient_id ON care_contexts(patient_id);
CREATE INDEX IF NOT EXISTS idx_care_contexts_abha_id ON care_contexts(abha_id);

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create triggers for updated_at
CREATE TRIGGER update_patients_updated_at
    BEFORE UPDATE ON patients
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_clinical_documents_updated_at
    BEFORE UPDATE ON clinical_documents
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_prior_authorizations_updated_at
    BEFORE UPDATE ON prior_authorizations
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_consent_artifacts_updated_at
    BEFORE UPDATE ON consent_artifacts
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_care_contexts_updated_at
    BEFORE UPDATE ON care_contexts
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Insert sample data for development (optional)
-- This can be removed for production deployments

-- Sample patients
INSERT INTO patients (patient_id, abha_id, name, date_of_birth, gender, phone, email, preferred_language)
VALUES 
    ('pat_001', '12-3456-7890-1234', 'Rajesh Kumar', '1985-06-15', 'M', '+919876543210', 'rajesh.kumar@example.com', 'hi-IN'),
    ('pat_002', '23-4567-8901-2345', 'Priya Sharma', '1990-03-22', 'F', '+919876543211', 'priya.sharma@example.com', 'mr-IN'),
    ('pat_003', '34-5678-9012-3456', 'Amit Patel', '1978-11-08', 'M', '+919876543212', 'amit.patel@example.com', 'en-IN')
ON CONFLICT (patient_id) DO NOTHING;

-- Grant permissions (adjust as needed for your deployment)
-- GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO bhao_user;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO bhao_user;

-- Create views for common queries
CREATE OR REPLACE VIEW v_pending_reviews AS
SELECT 
    cd.document_id,
    cd.patient_id,
    p.name AS patient_name,
    p.abha_id,
    cd.clinical_summary,
    cd.review_status,
    cd.created_at
FROM clinical_documents cd
JOIN patients p ON cd.patient_id = p.patient_id
WHERE cd.review_status = 'pending'
ORDER BY cd.created_at DESC;

CREATE OR REPLACE VIEW v_active_consents AS
SELECT 
    ca.consent_id,
    ca.abha_id,
    p.name AS patient_name,
    ca.purpose,
    ca.date_range_from,
    ca.date_range_to,
    ca.expiry,
    ca.status
FROM consent_artifacts ca
JOIN patients p ON ca.abha_id = p.abha_id
WHERE ca.status = 'granted' 
  AND ca.expiry > CURRENT_TIMESTAMP
ORDER BY ca.expiry ASC;

-- Database initialization complete
SELECT 'Database initialization complete!' AS status;
