import { useState } from "react";
import { useNavigate, Link , useLocation} from "react-router-dom";
import { useAuth } from "./AuthContext";


function Login(){

    const [ email, setEmail ] = useState("");
    const [ password, setPassword ] = useState("");
    const [ error, setError ] = useState("");

    const { login } = useAuth();
    const navigate = useNavigate();

    const location = useLocation();
    const successMessage = location.state?.message;

    async function handleSubmit(e){
        e.preventDefault();
        setError("");
        try{
            await login(email, password);
            navigate("/");
        }catch(e){
            setError(e.message);
        }

    }

    return (
          <div className="auth-container">
            <h2>Login</h2>

            {successMessage && (
                <p className="success-message">{successMessage}</p>
            )}

            <form onSubmit={handleSubmit}>
                <label>Email</label>
                <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                />

                <label>Password</label>
                <input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                />

                {error && <p className="error-message">{error}</p>}

                <button type="submit">Login</button>
            </form>

            <p>
                Don't have an account? <Link to="/register">Register</Link>
            </p>
        </div>
    );

}

export default Login;