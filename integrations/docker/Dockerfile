FROM scratch
ARG TARGETARCH=amd64
LABEL org.opencontainers.image.title="LogVeil" org.opencontainers.image.version="0.1.0-rc.4"
LABEL org.opencontainers.image.licenses="MIT OR Apache-2.0" org.opencontainers.image.source="https://github.com/RChefo/LogVeil"
COPY bin/${TARGETARCH}/logveil /logveil
COPY bin/${TARGETARCH}/THIRD-PARTY.txt /licenses/THIRD-PARTY.txt
COPY LICENSE /licenses/LogVeil
COPY presets /presets
USER 65532:65532
ENTRYPOINT ["/logveil"]
CMD ["redact","--profile","strict"]
