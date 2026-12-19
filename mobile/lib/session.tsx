import AsyncStorage from "@react-native-async-storage/async-storage";
import React, { createContext, useContext, useEffect, useState } from "react";

import { Patient, upsertPatient } from "./api";

const KEY = "richhealth.patient.v1";

interface SessionValue {
  patient: Patient | null;
  loading: boolean;
  signIn: (data: { full_name: string; email: string; phone: string }) => Promise<Patient>;
  signOut: () => Promise<void>;
}

const SessionContext = createContext<SessionValue | null>(null);

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [patient, setPatient] = useState<Patient | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    AsyncStorage.getItem(KEY)
      .then((raw) => {
        if (raw) setPatient(JSON.parse(raw) as Patient);
      })
      .finally(() => setLoading(false));
  }, []);

  async function signIn(data: { full_name: string; email: string; phone: string }) {
    const p = await upsertPatient(data);
    setPatient(p);
    await AsyncStorage.setItem(KEY, JSON.stringify(p));
    return p;
  }

  async function signOut() {
    setPatient(null);
    await AsyncStorage.removeItem(KEY);
  }

  return (
    <SessionContext.Provider value={{ patient, loading, signIn, signOut }}>
      {children}
    </SessionContext.Provider>
  );
}

export function useSession() {
  const ctx = useContext(SessionContext);
  if (!ctx) throw new Error("useSession must be used inside SessionProvider");
  return ctx;
}
