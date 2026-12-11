"use server";

import { revalidatePath } from "next/cache";

import { api, mapAppointment, toApiStatus } from "../api";
import { parseStringify } from "../utils";

//  CREATE APPOINTMENT
export const createAppointment = async (appointment: CreateAppointmentParams) => {
  try {
    const a = await api("/api/appointments", {
      method: "POST",
      body: JSON.stringify({
        patient_id: Number(appointment.patient),
        doctor_name: appointment.primaryPhysician,
        scheduled_at: appointment.schedule,
        reason: appointment.reason,
        notes: appointment.note,
      }),
    });
    revalidatePath("/admin");
    return parseStringify(mapAppointment(a));
  } catch (error) {
    console.error("An error occurred while creating a new appointment:", error);
  }
};

//  GET RECENT APPOINTMENTS
export const getRecentAppointmentList = async () => {
  try {
    const documents = ((await api("/api/appointments")) as any[]).map(mapAppointment);
    const count = (s: Status) => documents.filter((a) => a.status === s).length;
    return parseStringify({
      totalCount: documents.length,
      scheduledCount: count("scheduled"),
      pendingCount: count("pending"),
      cancelledCount: count("cancelled"),
      documents,
    });
  } catch (error) {
    console.error("An error occurred while retrieving the recent appointments:", error);
    return { totalCount: 0, scheduledCount: 0, pendingCount: 0, cancelledCount: 0, documents: [] };
  }
};

//  UPDATE APPOINTMENT (schedule / cancel)
export const updateAppointment = async ({ appointmentId, appointment }: UpdateAppointmentParams) => {
  try {
    const a = await api(`/api/appointments/${appointmentId}`, {
      method: "PATCH",
      body: JSON.stringify({
        status: toApiStatus(appointment.status),
        doctor_name: appointment.primaryPhysician,
        scheduled_at: appointment.schedule,
        cancellation_reason: appointment.cancellationReason,
      }),
    });
    revalidatePath("/admin");
    return parseStringify(mapAppointment(a));
  } catch (error) {
    console.error("An error occurred while updating the appointment:", error);
  }
};

// GET APPOINTMENT
export const getAppointment = async (appointmentId: string) => {
  try {
    return parseStringify(mapAppointment(await api(`/api/appointments/${appointmentId}`)));
  } catch (error) {
    console.error("An error occurred while retrieving the appointment:", error);
  }
};
