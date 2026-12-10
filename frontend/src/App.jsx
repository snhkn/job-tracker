import { useState, useEffect } from "react";
import {Routes, Route, useNavigate} from "react-router-dom";
import { apiFetch } from "./api";
import { useAuth } from "./AuthContext";


import JobForm from "./JobForm"
import JobList from "./JobList"
import JobDetails from "./JobDetails"
import ProtectedRoute from "./ProtectedRoute";
import PublicRoute from "./PublicRoute";
import Login from "./Login";
import Register from "./Register";
import "./App.css"

function App() {

  const [jobs, setJobs] = useState([]);
  const [jobsLoading, setJobsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [editingJob, setEditingJob] = useState(null);

  const {user, loading: authLoading, logout} = useAuth();

  const navigate = useNavigate();

  useEffect(() => {
    if (authLoading) return;

    if (!user) {
        setJobs([]);
        setJobsLoading(false);
        return;
    }

    async function getJobs() {
      try {
        const response = await apiFetch("/jobs");

        if (!response.ok) {
          throw new Error("Failed to load jobs.");
        }

        const data = await response.json();
        setJobs(data);

      } catch (e) {
        setError("Something went wrong while loading jobs.");
        console.log(e);
      } finally {
        setJobsLoading(false);
      }
    }

    setJobsLoading(true);
    getJobs();

  }, [user, authLoading]);

  //Delete a job
  const handleDeleted = (jobId) => {
    setJobs((prevJobs) =>
        prevJobs.filter((job) => job.id !== jobId)
    );
  };

  const handleEdit = (job) => {
    setEditingJob(job);
    navigate("/");
  };


  async function handleLogout() {
    try {
      await logout();
      setJobs([]);
      navigate("/login");
    } catch (error) {
      console.error("Logout failed:", error);
    }
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="header-inner">
          <div className="brand">
            <div className="brand-logo">JT</div>
            <div className="brand-text">
              <h1>Job Tracker</h1>
              <p>Keep your job search organized</p>
            </div>
          </div>

          {user && (
            <div className="user-menu">
              <span>{user.email}</span>
              <button className="btn btn-secondary" onClick={handleLogout}>
                Logout
              </button>
            </div>
          )}
        </div>
      </header>

      <main className="main-content">
        <Routes>
            {/* Public routes */}
            <Route element={<PublicRoute />}>
                <Route path="/login" element={<Login />} />
                <Route path="/register" element={<Register />} />
            </Route>

            {/* Protected routes */}
            <Route element={<ProtectedRoute />}>
                <Route path="/" element={
                    <>
                        <JobForm
                            key={editingJob?.id ?? "new"}
                            editingJob={editingJob}
                            onJobCreated={(createdJob) => {
                                setJobs(currentJobs => [...currentJobs, createdJob]);
                            }}
                            onJobUpdated={(editedJob) => {
                                setJobs(currentJobs => currentJobs.map(
                                    job => job.id === editedJob.id ? editedJob : job
                                ));
                                setEditingJob(null);
                            }}
                            onCancelEdit={() => setEditingJob(null)}
                        />

                        <JobList
                            jobs={jobs}
                            loading={jobsLoading}
                            error={error}
                            onJobDeleted={handleDeleted}
                            onJobEdit={(job) => setEditingJob(job)}
                        />
                    </>
                } />

                <Route
                    path="/jobs/:jobId"
                    element={<JobDetails onEdit={handleEdit} />}
                />
            </Route>
        </Routes>
      </main>
    </div>
  );

};

export default App;
