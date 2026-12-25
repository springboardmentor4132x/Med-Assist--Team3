import { useEffect } from "react";
import { useLocation } from "react-router-dom";

/** New application pages start at their heading rather than the previous page's offset. */
export function RouteScrollReset() {
  const { pathname } = useLocation();
  useEffect(() => { window.scrollTo(0, 0); }, [pathname]);
  return null;
}
