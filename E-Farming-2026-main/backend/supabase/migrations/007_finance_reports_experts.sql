-- AGRONEX – Migration 007: Complete Farm Finance, Expenses, Income, Loans & Expert Connect

-- 1. Add server-controlled account_role to user_profiles (farmer | expert | admin)
ALTER TABLE public.user_profiles
  ADD COLUMN IF NOT EXISTS account_role text NOT NULL DEFAULT 'farmer';

ALTER TABLE public.user_profiles
  DROP CONSTRAINT IF EXISTS ck_user_profiles_account_role;
ALTER TABLE public.user_profiles
  ADD CONSTRAINT ck_user_profiles_account_role
  CHECK (account_role IN ('farmer', 'expert', 'admin'));

-- 2. Enhance expenses table (title, season, optional validated receipt attachment, expanded categories)
ALTER TABLE public.expenses
  ADD COLUMN IF NOT EXISTS title text,
  ADD COLUMN IF NOT EXISTS season text,
  ADD COLUMN IF NOT EXISTS receipt_filename text,
  ADD COLUMN IF NOT EXISTS receipt_mime_type text,
  ADD COLUMN IF NOT EXISTS receipt_data bytea;

ALTER TABLE public.expenses
  DROP CONSTRAINT IF EXISTS expenses_category_check;
ALTER TABLE public.expenses
  DROP CONSTRAINT IF EXISTS ck_expenses_category;
ALTER TABLE public.expenses
  ADD CONSTRAINT ck_expenses_category
  CHECK (
    category IN (
      'seeds', 'fertilizer', 'fertilizers', 'pesticide', 'pesticides',
      'labor', 'labour', 'machinery', 'irrigation', 'transport',
      'transportation', 'fuel', 'land_preparation', 'equipment_maintenance',
      'electricity', 'storage', 'other'
    )
  );

ALTER TABLE public.expenses
  DROP CONSTRAINT IF EXISTS ck_expenses_season;
ALTER TABLE public.expenses
  ADD CONSTRAINT ck_expenses_season
  CHECK (season IS NULL OR season IN ('Kharif', 'Rabi', 'Summer', 'Perennial', 'Whole Year'));

-- 3. Enhance income table (unit, crop_name_text, season, payment_status, received_amount_inr, payment_mode, notes)
ALTER TABLE public.income
  ADD COLUMN IF NOT EXISTS crop_name_text text,
  ADD COLUMN IF NOT EXISTS season text,
  ADD COLUMN IF NOT EXISTS quantity numeric(12, 3),
  ADD COLUMN IF NOT EXISTS unit text,
  ADD COLUMN IF NOT EXISTS price_per_unit_inr numeric(12, 2),
  ADD COLUMN IF NOT EXISTS payment_status text NOT NULL DEFAULT 'received',
  ADD COLUMN IF NOT EXISTS received_amount_inr numeric(12, 2),
  ADD COLUMN IF NOT EXISTS payment_mode text,
  ADD COLUMN IF NOT EXISTS notes text;

-- Backfill received_amount_inr on existing records marked received
UPDATE public.income
SET received_amount_inr = amount_inr
WHERE received_amount_inr IS NULL AND payment_status = 'received';

ALTER TABLE public.income
  DROP CONSTRAINT IF EXISTS income_source_type_check;
ALTER TABLE public.income
  DROP CONSTRAINT IF EXISTS ck_income_source_type;
ALTER TABLE public.income
  ADD CONSTRAINT ck_income_source_type
  CHECK (source_type IN ('crop_sale', 'harvest_income', 'subsidy', 'fpo_dividend', 'byproduct', 'other'));

ALTER TABLE public.income
  DROP CONSTRAINT IF EXISTS ck_income_season;
ALTER TABLE public.income
  ADD CONSTRAINT ck_income_season
  CHECK (season IS NULL OR season IN ('Kharif', 'Rabi', 'Summer', 'Perennial', 'Whole Year'));

ALTER TABLE public.income
  DROP CONSTRAINT IF EXISTS ck_income_quantity_unit_non_negative;
ALTER TABLE public.income
  ADD CONSTRAINT ck_income_quantity_unit_non_negative
  CHECK (quantity IS NULL OR quantity >= 0);

ALTER TABLE public.income
  DROP CONSTRAINT IF EXISTS ck_income_price_unit_non_negative;
ALTER TABLE public.income
  ADD CONSTRAINT ck_income_price_unit_non_negative
  CHECK (price_per_unit_inr IS NULL OR price_per_unit_inr >= 0);

ALTER TABLE public.income
  DROP CONSTRAINT IF EXISTS ck_income_unit;
ALTER TABLE public.income
  ADD CONSTRAINT ck_income_unit
  CHECK (unit IS NULL OR unit IN ('kg', 'quintal', 'tonne', 'bag', 'crate', 'piece', 'litre', 'dozen', 'other'));

ALTER TABLE public.income
  DROP CONSTRAINT IF EXISTS ck_income_payment_status;
ALTER TABLE public.income
  ADD CONSTRAINT ck_income_payment_status
  CHECK (payment_status IN ('received', 'pending', 'partial'));

ALTER TABLE public.income
  DROP CONSTRAINT IF EXISTS ck_income_received_bounds;
ALTER TABLE public.income
  ADD CONSTRAINT ck_income_received_bounds
  CHECK (received_amount_inr IS NULL OR (received_amount_inr >= 0 AND received_amount_inr <= amount_inr));

ALTER TABLE public.income
  DROP CONSTRAINT IF EXISTS ck_income_payment_mode;
ALTER TABLE public.income
  ADD CONSTRAINT ck_income_payment_mode
  CHECK (payment_mode IS NULL OR payment_mode IN ('cash', 'upi', 'bank_transfer', 'credit', 'cheque'));

-- 4. Loans & Loan Repayments (strictly separated from farming income)
CREATE TABLE IF NOT EXISTS public.loans (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  farm_id uuid REFERENCES public.farms(id) ON DELETE SET NULL,
  lender_name text NOT NULL,
  loan_purpose text,
  principal_amount_inr numeric(12, 2) NOT NULL CHECK (principal_amount_inr > 0),
  interest_rate_pct numeric(5, 2) NOT NULL DEFAULT 0 CHECK (interest_rate_pct >= 0 AND interest_rate_pct <= 100),
  loan_date date NOT NULL,
  repayment_schedule text CHECK (repayment_schedule IS NULL OR repayment_schedule IN ('monthly', 'quarterly', 'seasonal', 'lump_sum', 'other')),
  amount_repaid_inr numeric(12, 2) NOT NULL DEFAULT 0 CHECK (amount_repaid_inr >= 0),
  interest_paid_inr numeric(12, 2) NOT NULL DEFAULT 0 CHECK (interest_paid_inr >= 0),
  outstanding_principal_inr numeric(12, 2) NOT NULL CHECK (outstanding_principal_inr >= 0),
  status text NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'closed')),
  notes text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_loans_user_id ON public.loans (user_id);
CREATE INDEX IF NOT EXISTS idx_loans_farm_id ON public.loans (farm_id);

CREATE TABLE IF NOT EXISTS public.loan_repayments (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  loan_id uuid NOT NULL REFERENCES public.loans(id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  payment_date date NOT NULL,
  principal_paid_inr numeric(12, 2) NOT NULL DEFAULT 0 CHECK (principal_paid_inr >= 0),
  interest_paid_inr numeric(12, 2) NOT NULL DEFAULT 0 CHECK (interest_paid_inr >= 0),
  payment_mode text CHECK (payment_mode IS NULL OR payment_mode IN ('cash', 'upi', 'bank_transfer', 'cheque', 'other')),
  notes text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_loan_repayments_loan_id ON public.loan_repayments (loan_id);
CREATE INDEX IF NOT EXISTS idx_loan_repayments_user_id ON public.loan_repayments (user_id);

ALTER TABLE public.loans ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "loans_owner_all" ON public.loans;
CREATE POLICY "loans_owner_all" ON public.loans
  FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

ALTER TABLE public.loan_repayments ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "loan_repayments_owner_all" ON public.loan_repayments;
CREATE POLICY "loan_repayments_owner_all" ON public.loan_repayments
  FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

-- 5. Expert Connect tables
CREATE TABLE IF NOT EXISTS public.expert_profiles (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid UNIQUE REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  full_name text NOT NULL,
  specialization text NOT NULL,
  experience_years integer NOT NULL DEFAULT 0 CHECK (experience_years >= 0),
  qualifications text,
  qualifications_verified boolean NOT NULL DEFAULT false,
  location text NOT NULL,
  consultation_method text NOT NULL DEFAULT 'online' CHECK (consultation_method IN ('online', 'phone', 'field_visit', 'hybrid')),
  availability_status text NOT NULL DEFAULT 'available' CHECK (availability_status IN ('available', 'busy', 'unavailable')),
  bio text,
  approval_status text NOT NULL DEFAULT 'pending' CHECK (approval_status IN ('pending', 'approved', 'rejected', 'suspended')),
  approved_by uuid REFERENCES public.user_profiles(id) ON DELETE SET NULL,
  approved_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_expert_profiles_approval_avail ON public.expert_profiles (approval_status, availability_status);

CREATE TABLE IF NOT EXISTS public.consultation_requests (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  farmer_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  expert_id uuid REFERENCES public.expert_profiles(id) ON DELETE SET NULL,
  farm_id uuid REFERENCES public.farms(id) ON DELETE SET NULL,
  crop_id uuid REFERENCES public.crops(id) ON DELETE SET NULL,
  crop_name text,
  specialization text NOT NULL,
  title text NOT NULL,
  problem_description text NOT NULL,
  preferred_method text NOT NULL DEFAULT 'online' CHECK (preferred_method IN ('online', 'phone', 'field_visit', 'hybrid')),
  status text NOT NULL DEFAULT 'pending_assignment' CHECK (status IN ('submitted', 'pending_assignment', 'assigned', 'in_progress', 'answered', 'closed')),
  attachment_filename text,
  attachment_mime_type text,
  attachment_data bytea,
  assigned_at timestamptz,
  closed_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_consult_req_farmer_id ON public.consultation_requests (farmer_id);
CREATE INDEX IF NOT EXISTS idx_consult_req_expert_id ON public.consultation_requests (expert_id);
CREATE INDEX IF NOT EXISTS idx_consult_req_status ON public.consultation_requests (status);

CREATE TABLE IF NOT EXISTS public.consultation_responses (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  request_id uuid NOT NULL REFERENCES public.consultation_requests(id) ON DELETE CASCADE,
  responder_user_id uuid NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
  responder_role text NOT NULL CHECK (responder_role IN ('expert', 'farmer', 'admin')),
  message text NOT NULL,
  recommendations text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_consult_resp_request_id ON public.consultation_responses (request_id);

ALTER TABLE public.expert_profiles ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "expert_profiles_select_approved_or_owner" ON public.expert_profiles;
CREATE POLICY "expert_profiles_select_approved_or_owner" ON public.expert_profiles
  FOR SELECT USING (approval_status = 'approved' OR auth.uid() = user_id);
DROP POLICY IF EXISTS "expert_profiles_manage_owner" ON public.expert_profiles;
CREATE POLICY "expert_profiles_manage_owner" ON public.expert_profiles
  FOR ALL USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

ALTER TABLE public.consultation_requests ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "consult_req_farmer_or_assigned_expert" ON public.consultation_requests;
CREATE POLICY "consult_req_farmer_or_assigned_expert" ON public.consultation_requests
  FOR ALL
  USING (
    auth.uid() = farmer_id
    OR EXISTS (
      SELECT 1 FROM public.expert_profiles ep
      WHERE ep.id = consultation_requests.expert_id AND ep.user_id = auth.uid()
    )
  )
  WITH CHECK (
    auth.uid() = farmer_id
    OR EXISTS (
      SELECT 1 FROM public.expert_profiles ep
      WHERE ep.id = consultation_requests.expert_id AND ep.user_id = auth.uid()
    )
  );

ALTER TABLE public.consultation_responses ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "consult_resp_participants" ON public.consultation_responses;
CREATE POLICY "consult_resp_participants" ON public.consultation_responses
  FOR ALL
  USING (
    EXISTS (
      SELECT 1 FROM public.consultation_requests cr
      LEFT JOIN public.expert_profiles ep ON ep.id = cr.expert_id
      WHERE cr.id = consultation_responses.request_id
        AND (cr.farmer_id = auth.uid() OR ep.user_id = auth.uid())
    )
  )
  WITH CHECK (auth.uid() = responder_user_id);
