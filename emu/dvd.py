import os


class XboxDVDImage:
    """Read-only access to raw Xbox DVD images using the XDVDFS filesystem."""

    SECTOR_SIZE = 2048
    VOLUME_DESCRIPTOR_SECTOR = 32
    VOLUME_DESCRIPTOR_SIZE = 28
    VOLUME_MAGIC = b"MICROSOFT*XBOX*MEDIA"
    DIRECTORY_ATTRIBUTE = 0x10
    PARTITION_OFFSETS = (
        0,
        0x18300000,
        0x02080000,
        0x0FD90000,
        0xFB20,
        0x20600,
    )

    def __init__(self, path):
        self.path = os.fspath(path)
        self._file = open(self.path, "rb")
        self._image_size = os.fstat(self._file.fileno()).st_size
        self.size = self._image_size
        try:
            (
                self.partition_offset,
                self.root_sector,
                self.root_size,
            ) = self._read_volume_descriptor()
            self._validate_extent(
                self.partition_offset + self.root_sector * self.SECTOR_SIZE,
                self.root_size,
                "XDVDFS root directory",
            )
        except (OSError, TypeError, ValueError):
            self._file.close()
            raise

    def close(self):
        self._file.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def _validate_extent(self, offset, length, description):
        if offset < 0 or length < 0 or offset > self._image_size:
            raise ValueError(f"{description} lies outside the DVD image.")
        if length > self._image_size - offset:
            raise ValueError(f"{description} lies outside the DVD image.")

    def read_at(self, offset, length):
        if not isinstance(offset, int) or not isinstance(length, int):
            raise TypeError("DVD image offsets and lengths must be integers.")
        self._validate_extent(offset, length, "DVD image read")
        self._file.seek(offset)
        payload = self._file.read(length)
        if len(payload) != length:
            raise ValueError("DVD image changed or ended during a read.")
        return payload

    def read_sectors(self, lba, count=1):
        if not isinstance(lba, int) or not isinstance(count, int):
            raise TypeError("DVD sector address and count must be integers.")
        if lba < 0 or count < 0:
            raise ValueError("DVD sector address and count cannot be negative.")
        return self.read_at(
            lba * self.SECTOR_SIZE,
            count * self.SECTOR_SIZE,
        )

    def _read_volume_descriptor(self):
        descriptor_offset = self.VOLUME_DESCRIPTOR_SECTOR * self.SECTOR_SIZE
        for partition_offset in self.PARTITION_OFFSETS:
            offset = partition_offset + descriptor_offset
            if offset > self._image_size:
                continue
            if self._image_size - offset < self.VOLUME_DESCRIPTOR_SIZE:
                continue
            descriptor = self.read_at(offset, self.VOLUME_DESCRIPTOR_SIZE)
            if descriptor[: len(self.VOLUME_MAGIC)] != self.VOLUME_MAGIC:
                continue

            root_sector = int.from_bytes(descriptor[20:24], "little")
            root_size = int.from_bytes(descriptor[24:28], "little")
            if root_size < 14:
                raise ValueError("XDVDFS root directory is too small.")
            return partition_offset, root_sector, root_size

        raise ValueError("No XDVDFS volume descriptor found in the DVD image.")

    def read_file(self, path):
        if not isinstance(path, str):
            raise TypeError("XDVDFS file path must be a string.")
        components = [part for part in path.replace("\\", "/").split("/") if part]
        if not components:
            raise ValueError("XDVDFS file path cannot be empty.")

        directory_sector = self.root_sector
        directory_size = self.root_size
        entry = None
        for index, component in enumerate(components):
            entry = self._find_entry(directory_sector, directory_size, component)
            if index < len(components) - 1:
                if not entry["is_directory"]:
                    raise FileNotFoundError(path)
                directory_sector = entry["sector"]
                directory_size = entry["size"]
            elif entry["is_directory"]:
                raise IsADirectoryError(path)

        offset = self.partition_offset + entry["sector"] * self.SECTOR_SIZE
        return self.read_at(offset, entry["size"])

    def _find_entry(self, directory_sector, directory_size, name):
        try:
            name_bytes = name.encode("ascii")
        except UnicodeEncodeError as error:
            raise ValueError("XDVDFS paths must use ASCII characters.") from error
        if not name_bytes or len(name_bytes) > 255:
            raise ValueError("XDVDFS path components must be 1-255 bytes.")

        directory_offset = (
            self.partition_offset + directory_sector * self.SECTOR_SIZE
        )
        self._validate_extent(
            directory_offset,
            directory_size,
            "XDVDFS directory",
        )
        requested_name = name_bytes.lower()
        node_offset_units = 0
        visited = set()

        while True:
            node_offset = node_offset_units * 4
            if node_offset in visited:
                raise ValueError("XDVDFS directory tree contains a cycle.")
            visited.add(node_offset)

            if node_offset + 14 > directory_size:
                raise ValueError("XDVDFS directory entry header is truncated.")
            sector_remaining = self.SECTOR_SIZE - (
                node_offset % self.SECTOR_SIZE
            )
            header = self.read_at(
                directory_offset + node_offset,
                min(14, sector_remaining),
            )
            if len(header) != 14:
                raise ValueError("XDVDFS directory entry crosses a sector.")

            left = int.from_bytes(header[0:2], "little")
            right = int.from_bytes(header[2:4], "little")
            file_sector = int.from_bytes(header[4:8], "little")
            file_size = int.from_bytes(header[8:12], "little")
            attributes = header[12]
            name_length = header[13]
            name_end = node_offset + 14 + name_length
            entry_end = node_offset + ((14 + name_length + 3) & ~3)
            if not name_length or name_end > directory_size:
                raise ValueError("XDVDFS directory entry name is invalid.")
            if entry_end > directory_size:
                raise ValueError("XDVDFS directory entry exceeds its bounds.")
            if entry_end > node_offset + sector_remaining:
                raise ValueError("XDVDFS directory entry crosses a sector.")

            entry_name = self.read_at(
                directory_offset + node_offset + 14,
                name_length,
            ).lower()
            if requested_name == entry_name:
                self._validate_extent(
                    self.partition_offset + file_sector * self.SECTOR_SIZE,
                    file_size,
                    "XDVDFS file",
                )
                return {
                    "sector": file_sector,
                    "size": file_size,
                    "is_directory": bool(
                        attributes & self.DIRECTORY_ATTRIBUTE
                    ),
                }

            next_node = left if requested_name < entry_name else right
            if next_node == 0:
                raise FileNotFoundError(name)
            if len(visited) > directory_size // 14:
                raise ValueError("XDVDFS directory tree exceeds its bounds.")
            node_offset_units = next_node
