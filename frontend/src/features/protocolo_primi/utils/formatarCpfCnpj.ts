// frontend\src\features\protocolo_primi\utils\formatarCpfCnpj.ts
export function somenteDigitos(valor: string): string {
  return valor.replace(/\D/g, "");
}

export function formatarCpfCnpj(valor: string): string {
  const digitos = somenteDigitos(valor).slice(0, 14);

  if (digitos.length <= 11) {
    return digitos
      .replace(/^(\d{3})(\d)/, "$1.$2")
      .replace(/^(\d{3})\.(\d{3})(\d)/, "$1.$2.$3")
      .replace(/\.(\d{3})(\d)/, ".$1-$2");
  }

  return digitos
    .replace(/^(\d{2})(\d)/, "$1.$2")
    .replace(/^(\d{2})\.(\d{3})(\d)/, "$1.$2.$3")
    .replace(/\.(\d{3})(\d)/, ".$1/$2")
    .replace(/(\d{4})(\d)/, "$1-$2");
}