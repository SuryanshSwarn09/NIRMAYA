import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import { jwtVerify } from "jose";

const PORTAL_BY_ROLE: Record<string, string> = {
  patient: "/patient",
  doctor: "/doctor",
  lab: "/lab",
  pharmacy: "/pharmacy",
  hospital_admin: "/admin",
  district_admin: "/admin",
  admin: "/admin",
};

const PROTECTED_PREFIXES = ["/patient", "/doctor", "/lab", "/pharmacy", "/admin"];

async function verifyRoleFromCookie(token: string | undefined): Promise<string | null> {
  if (!token) return null;
  const secret = process.env.JWT_SECRET_KEY || process.env.SECRET_KEY;
  if (!secret) {
    if (process.env.NODE_ENV === "production") return null;
    return null;
  }
  try {
    const { payload } = await jwtVerify(token, new TextEncoder().encode(secret), {
      algorithms: ["HS256"],
    });
    const role = typeof payload.role === "string" ? payload.role.toLowerCase() : null;
    return role && role in PORTAL_BY_ROLE ? role : null;
  } catch {
    return null;
  }
}

export async function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const rawToken = request.cookies.get("nirmaya_token")?.value;
  const role = await verifyRoleFromCookie(rawToken);

  const isAuthPage = pathname === "/login" || pathname === "/register";
  if (isAuthPage && role) {
    return NextResponse.redirect(new URL(PORTAL_BY_ROLE[role], request.url));
  }

  const isProtected = PROTECTED_PREFIXES.some((p) => pathname.startsWith(p));
  if (!isProtected) return NextResponse.next();

  if (!role) {
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set("returnUrl", pathname);
    const resp = NextResponse.redirect(loginUrl);
    if (rawToken) resp.cookies.delete("nirmaya_token");
    return resp;
  }

  if (role === "admin") return NextResponse.next();

  const allowedPrefix = PORTAL_BY_ROLE[role];
  if (!pathname.startsWith(allowedPrefix)) {
    return NextResponse.redirect(new URL(allowedPrefix, request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    "/login",
    "/register",
    "/patient/:path*",
    "/doctor/:path*",
    "/lab/:path*",
    "/pharmacy/:path*",
    "/admin/:path*",
  ],
};
