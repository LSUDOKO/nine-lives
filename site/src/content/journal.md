The kernel keeps the memory, the registers and the packets. It does not know what the devices were told: where their rings are, which features are on, which interrupt goes where. That was only in the monitor's own memory.

So each device writes it to the journal before the machine goes on from the write. A part of the journal has two pages. The new text goes to the page that is not in use, and then one store of a number puts that page in use. A monitor that dies at any instruction leaves each part as it was, or as it is.

Several processors may write the same part at the same time, one after the other. So a page names the exits of every processor that still waits for its answer.

Queue positions are not in the journal. The machine's memory says them, and a note for each request would cost every request.
