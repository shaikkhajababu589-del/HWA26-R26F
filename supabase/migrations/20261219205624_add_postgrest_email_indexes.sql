-- Align non-unique query indexes with PostgREST exact-match filters on normalized lowercase emails
DROP INDEX IF EXISTS public.jobs_manager_email_lower_posted_idx;
DROP INDEX IF EXISTS public.applications_worker_email_lower_date_idx;
DROP INDEX IF EXISTS public.applications_manager_email_lower_date_idx;
DROP INDEX IF EXISTS public.applications_worker_status_idx;
DROP INDEX IF EXISTS public.saved_jobs_worker_email_lower_date_idx;
DROP INDEX IF EXISTS public.offers_worker_email_lower_date_idx;
DROP INDEX IF EXISTS public.offers_manager_email_lower_date_idx;
DROP INDEX IF EXISTS public.messages_from_email_lower_date_idx;
DROP INDEX IF EXISTS public.messages_to_email_lower_date_idx;
DROP INDEX IF EXISTS public.messages_unread_idx;
DROP INDEX IF EXISTS public.notifications_to_email_lower_date_idx;

CREATE INDEX jobs_manager_email_posted_idx ON public.jobs (manager_email, posted DESC);
CREATE INDEX applications_worker_email_date_idx ON public.applications (worker_email, date DESC);
CREATE INDEX applications_manager_email_date_idx ON public.applications (manager_email, date DESC);
CREATE INDEX applications_worker_status_idx ON public.applications (worker_email, status);
CREATE INDEX saved_jobs_worker_email_date_idx ON public.saved_jobs (worker_email, date DESC);
CREATE INDEX offers_worker_email_date_idx ON public.offers (worker_email, date DESC);
CREATE INDEX offers_manager_email_date_idx ON public.offers (manager_email, date DESC);
CREATE INDEX messages_from_email_date_idx ON public.messages (from_email, date ASC);
CREATE INDEX messages_to_email_date_idx ON public.messages (to_email, date ASC);
CREATE INDEX messages_unread_idx ON public.messages (to_email, from_email) WHERE read = false;
CREATE INDEX notifications_to_email_date_idx ON public.notifications (to_email, date DESC);

NOTIFY pgrst, 'reload schema';
