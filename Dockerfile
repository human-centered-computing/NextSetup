FROM docker.io/library/python@sha256:b47659d21a60135f52f162f9a9234784dcef99bdbaf6cd57c8486bfd0eddb29d
WORKDIR /opt/nextsetup
COPY bootstrap/profile_catalog.py bootstrap/catalog.json bootstrap/catalog_server.py bootstrap/catalog.html bootstrap/catalog.js ./
USER 65534:65534
EXPOSE 18620
LABEL org.opencontainers.image.source="https://github.com/human-centered-computing/NextSetup"
ENTRYPOINT ["python3", "-B", "catalog_server.py"]
