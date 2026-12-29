"""Express waves online: a positions-only simulator, the simple rules to compare with, and a leaderless start-up protocol.

simulator     event-driven simulator for robots on arbitrary closed loops; the IROS paper's rules, repaired max-consensus, playback of plans
instances     teams to test on
timetables    centrally timed waves and common speeds on a chain, as references
protocol      the leaderless protocols, in a fixed-step world with clocks, noise, lost meetings, lost robots: waves (cpp/robot.hpp) and, for
              square grids, the mirror rule (cpp/mirror.hpp)
methods       every method, disturbance and bad start that the tables use, by name
tables_*      one entry per published table; command line: ew-online
"""

__version__ = "0.1.0"
