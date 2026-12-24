// frontend/src/hooks/useToast.ts
////////////////////////////////////////////
// --- Hook para disparar notificações ---
////////////////////////////////////////////

import { useToastContext } from "../contexts/ToastContext";

export function useToast() {
  const { toastSuccess, toastError, toastWarning, toastInfo, showToast } = useToastContext();
  return { toastSuccess, toastError, toastWarning, toastInfo, showToast };
}