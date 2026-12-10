import { createContext, useContext, useEffect, useState } from "react";
import { apiFetch } from "./api";

const AuthContext = createContext(null);

export function AuthProvider({children}){
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);

    // Check authentication when the app starts
    useEffect(() => {
        async function checkAuthentication() {
            try {
                const response = await apiFetch("/auth/me");

                if (response.ok) {
                    const data = await response.json();
                    setUser(data);
                } else {
                    setUser(null);
                }
            } catch (e) {
                console.error("Authentication check failed:", e);
                setUser(null);
            } finally {
                setLoading(false);
            }
        }

        checkAuthentication();
    }, []);


    async function login(email, password) {
        const response = await apiFetch("/auth/login", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ email, password })
        });

        if (!response.ok) {
            throw new Error("Invalid email or password");
        }

        const response2 = await apiFetch("/auth/me");

        if (!response2.ok) {
            throw new Error("Failed to load authenticated user");
        }

        const data = await response2.json();
        setUser(data);
    }

   async function logout() {
        const response = await apiFetch("/auth/logout", {
            method: "POST"
        });

        if (!response.ok) {
            throw new Error("Failed to logout");
        }

        setUser(null);
    }

    return (
        <AuthContext.Provider value={{ user, loading, login, logout }}>
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth(){
    return useContext(AuthContext);
}