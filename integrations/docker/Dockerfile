FROM scratch
ARG TARGETARCH=amd64
LABEL org.opencontainers.image.title="LogVeil" org.opencontainers.image.version="0.1.0-rc.4"
COPY bin/${TARGETARCH}/logveil /logveil
COPY bin/${TARGETARCH}/THIRD-PARTY.txt /licenses/THIRD-PARTY.txt
COPY LICENSE /licenses/PROVISIONAL-MIT
COPY presets /presets
USER 65532:65532
ENTRYPOINT ["/logveil"]
CMD ["redact","--profile","strict"]
