"use server";

import { api, mapPatient } from "../api";
import { parseStringify } from "../utils";

// CREATE USER (upserts a patient by email in the RichHealth API)
export const createUser = async (user: CreateUserParams) => {
  try {
    const p = await api("/api/patients", {
      method: "POST",
      body: JSON.stringify({ full_name: user.name, email: user.email, phone: user.phone }),
    });
    return parseStringify(mapPatient(p));
  } catch (error) {
    console.error("An error occurred while creating a new user:", error);
  }
};

// GET USER
export const getUser = async (userId: string) => {
  try {
    return parseStringify(mapPatient(await api(`/api/patients/${userId}`)));
  } catch (error) {
    console.error("An error occurred while retrieving the user details:", error);
  }
};

// REGISTER PATIENT (identification document upload is not stored in this build)
export const registerPatient = async ({
  identificationDocument,
  userId,
  name,
  email,
  phone,
  birthDate,
  allergies,
  ...profile
}: RegisterUserParams) => {
  try {
    const p = await api(`/api/patients/${userId}/register`, {
      method: "PUT",
      body: JSON.stringify({
        date_of_birth: new Date(birthDate).toISOString().slice(0, 10),
        allergies: allergies || null,
        profile: { ...profile, registered: true },
      }),
    });
    return parseStringify(mapPatient(p));
  } catch (error) {
    console.error("An error occurred while registering the patient:", error);
  }
};

// GET PATIENT (only once registration is complete)
export const getPatient = async (userId: string) => {
  try {
    const p = mapPatient(await api(`/api/patients/${userId}`));
    return p.registered ? parseStringify(p) : undefined;
  } catch (error) {
    console.error("An error occurred while retrieving the patient details:", error);
  }
};
