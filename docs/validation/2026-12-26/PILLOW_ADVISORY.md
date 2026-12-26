# Pillow advisory applicability

The production dependency audit flags Pillow 13.0.0 for [GHSA-rr9w-vmjp-9cg9 / CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9). On 26 December 2026, the vendor advisory lists no patched release and PyPI's latest published Pillow version is 13.0.0.

Pillow is a required transitive dependency of ReportLab. The report export implementation uses text, fonts and drawing primitives; it does not call ImageMath. Application routes do not accept image uploads or image-processing requests. No reachable use of the affected operation was found in the application code review.

The package remains pinned. Removing a required dependency, claiming an unavailable patched release or suppressing the finding would not fix the advisory. Continue checking official releases and upgrade when a supported fix is available. Review this assessment before introducing image uploads, image processing or image-based report content. This note records applicability; it does not claim the upstream package is patched.
