-- Task 9a: tables. Run automatically by the container on first start.

CREATE TABLE district (
    district_id  SMALLINT PRIMARY KEY,
    name         VARCHAR(60) NOT NULL UNIQUE,
    latitude     DOUBLE PRECISION NOT NULL,
    longitude    DOUBLE PRECISION NOT NULL
);

-- 1. Sensors ---------------------------------------------------------------

CREATE TABLE owner (
    owner_id    SMALLINT PRIMARY KEY,
    owner_type  VARCHAR(12)  NOT NULL CHECK (owner_type IN ('municipality', 'private')),
    name        VARCHAR(100) NOT NULL,
    address     VARCHAR(200) NOT NULL,
    phone       VARCHAR(20)  NOT NULL,
    email       VARCHAR(100) NOT NULL
);

CREATE TABLE sensor_type (
    type_code  VARCHAR(12) PRIMARY KEY
               CHECK (type_code IN ('air_quality', 'traffic', 'energy', 'waste', 'lighting')),
    measure    VARCHAR(40) NOT NULL,
    unit       VARCHAR(12) NOT NULL
);

CREATE TABLE sensor (
    sensor_id     UUID PRIMARY KEY,
    type_code     VARCHAR(12) NOT NULL REFERENCES sensor_type,
    owner_id      SMALLINT    NOT NULL REFERENCES owner,
    district_id   SMALLINT    NOT NULL REFERENCES district,
    latitude      DOUBLE PRECISION NOT NULL,
    longitude     DOUBLE PRECISION NOT NULL,
    status        VARCHAR(14) NOT NULL CHECK (status IN ('active', 'maintenance', 'out_of_service')),
    installed_on  DATE        NOT NULL
);

CREATE TABLE sensor_reading (
    sensor_id  UUID             NOT NULL REFERENCES sensor,
    ts         TIMESTAMPTZ      NOT NULL,
    value      DOUBLE PRECISION NOT NULL CHECK (value >= 0),
    PRIMARY KEY (sensor_id, ts)
);

-- 2. Maintenance -----------------------------------------------------------

CREATE TABLE technician (
    technician_id  SMALLINT PRIMARY KEY,
    name           VARCHAR(100) NOT NULL,
    certification  VARCHAR(60)  NOT NULL   -- mandatory: only certified technicians
);

CREATE TABLE intervention (
    intervention_id   INTEGER PRIMARY KEY,
    sensor_id         UUID          NOT NULL REFERENCES sensor,
    performed_at      TIMESTAMPTZ   NOT NULL,
    nature            VARCHAR(10)   NOT NULL CHECK (nature IN ('predictive', 'corrective', 'curative')),
    duration_min      INTEGER       NOT NULL CHECK (duration_min > 0),
    cost_tnd          NUMERIC(8, 2) NOT NULL CHECK (cost_tnd >= 0),
    co2_reduction_kg  NUMERIC(8, 2) NOT NULL CHECK (co2_reduction_kg >= 0),
    ai_verdict        VARCHAR(8)    NOT NULL CHECK (ai_verdict IN ('approved', 'rejected')),
    ai_confidence     NUMERIC(3, 2) NOT NULL CHECK (ai_confidence BETWEEN 0 AND 1)
);

-- The primary key prevents one technician from holding both roles.
CREATE TABLE intervention_technician (
    intervention_id  INTEGER     NOT NULL REFERENCES intervention ON DELETE CASCADE,
    technician_id    SMALLINT    NOT NULL REFERENCES technician,
    role             VARCHAR(10) NOT NULL CHECK (role IN ('performer', 'validator')),
    PRIMARY KEY (intervention_id, technician_id)
);

-- 3. Citizens --------------------------------------------------------------

CREATE TABLE citizen (
    citizen_id        INTEGER PRIMARY KEY,
    name              VARCHAR(100)  NOT NULL,
    address           VARCHAR(200)  NOT NULL,
    phone             VARCHAR(20)   NOT NULL,
    email             VARCHAR(100)  NOT NULL UNIQUE,
    engagement_score  NUMERIC(4, 1) NOT NULL CHECK (engagement_score BETWEEN 0 AND 100)
);

CREATE TABLE citizen_mobility (
    citizen_id  INTEGER     NOT NULL REFERENCES citizen ON DELETE CASCADE,
    mode        VARCHAR(16) NOT NULL
                CHECK (mode IN ('walking', 'cycling', 'public_transport', 'carpooling', 'car')),
    PRIMARY KEY (citizen_id, mode)
);

CREATE TABLE consultation (
    consultation_id  INTEGER PRIMARY KEY,
    title            VARCHAR(150) NOT NULL,
    held_on          DATE         NOT NULL
);

CREATE TABLE participation (
    citizen_id       INTEGER NOT NULL REFERENCES citizen ON DELETE CASCADE,
    consultation_id  INTEGER NOT NULL REFERENCES consultation,
    PRIMARY KEY (citizen_id, consultation_id)
);

-- 4. Autonomous vehicles ---------------------------------------------------

CREATE TABLE vehicle (
    license_plate  VARCHAR(12) PRIMARY KEY,
    vehicle_type   VARCHAR(12) NOT NULL CHECK (vehicle_type IN ('shuttle', 'waste_truck', 'sweeper')),
    energy         VARCHAR(10) NOT NULL CHECK (energy IN ('electric', 'hybrid', 'hydrogen'))
);

CREATE TABLE vehicle_position (
    license_plate  VARCHAR(12)      NOT NULL REFERENCES vehicle,
    ts             TIMESTAMPTZ      NOT NULL,
    latitude       DOUBLE PRECISION NOT NULL,
    longitude      DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (license_plate, ts)
);

CREATE TABLE trip (
    license_plate   VARCHAR(12)   NOT NULL REFERENCES vehicle,
    started_at      TIMESTAMPTZ   NOT NULL,
    origin_id       SMALLINT      NOT NULL REFERENCES district,
    destination_id  SMALLINT      NOT NULL REFERENCES district,
    duration_min    INTEGER       NOT NULL CHECK (duration_min > 0),
    co2_saved_kg    NUMERIC(8, 3) NOT NULL,
    PRIMARY KEY (license_plate, started_at),
    CHECK (origin_id <> destination_id)
);

-- Index for the "last 24 hours" filter (primary keys are already indexed).
CREATE INDEX idx_reading_ts ON sensor_reading (ts);

-- Specification rule: at least two technicians, one performs, another validates.
-- Deferred to COMMIT because the intervention is inserted before its technicians.
CREATE FUNCTION check_two_technicians() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    v_ids INTEGER[];
BEGIN
    IF TG_OP = 'INSERT' THEN
        v_ids := ARRAY[NEW.intervention_id];
    ELSIF TG_OP = 'DELETE' THEN
        v_ids := ARRAY[OLD.intervention_id];
    ELSE
        v_ids := ARRAY[OLD.intervention_id, NEW.intervention_id];
    END IF;

    IF EXISTS (
        SELECT 1
        FROM intervention i
        WHERE i.intervention_id = ANY (v_ids)
          AND (SELECT count(DISTINCT role) FROM intervention_technician t
               WHERE t.intervention_id = i.intervention_id) < 2
    ) THEN
        RAISE EXCEPTION 'Intervention % needs one performer and one validator', v_ids
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NULL;
END $$;

CREATE CONSTRAINT TRIGGER two_technicians_on_intervention
    AFTER INSERT ON intervention
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION check_two_technicians();

CREATE CONSTRAINT TRIGGER two_technicians_on_assignment
    AFTER UPDATE OR DELETE ON intervention_technician
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION check_two_technicians();
