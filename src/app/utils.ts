// Browser-safe
export function basename(p: string, ext?: string): string {
    let name = p.split(/[\\/]/).pop() ?? '';
    if (ext && name.endsWith(ext)) name = name.slice(0, -ext.length);
    return name;
}