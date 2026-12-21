#!/usr/bin/env python3
"""
BibTeX Formatter and Cleaner
Format, clean, sort, and deduplicate BibTeX files.

Writing is opt-in: pass --output to write elsewhere, or --in-place to
overwrite the input. Neither flag prints the result to stdout and leaves the
input untouched.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
import tempfile
from collections import OrderedDict
from pathlib import Path
from typing import Dict, List, Optional

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))

from _common import (  # noqa: E402
    FIELD_ORDER,
    citation_key,
    format_pages,
    normalize_authors,
    normalize_doi,
    _Macro,
    parse_bibtex_document_file,
    parse_bibtex_file,
    render_entry,
)


class BibTeXFormatter:
    """Format and clean BibTeX entries."""

    def __init__(self):
        # Standard field order for readability
        self.field_order = list(FIELD_ORDER)

    def parse_bibtex_file(self, filepath: str) -> List[Dict]:
        """
        Parse BibTeX file and extract entries.

        Args:
            filepath: Path to BibTeX file

        Returns:
            List of entry dictionaries
        """
        return parse_bibtex_file(filepath)

    def format_entry(self, entry: Dict) -> str:
        """
        Format a single BibTeX entry.

        Args:
            entry: Entry dictionary

        Returns:
            Formatted BibTeX string
        """
        return render_entry(entry['type'], entry['key'], entry['fields'])

    def fix_common_issues(self, entry: Dict) -> Dict:
        """
        Fix common formatting issues in entry.

        Args:
            entry: Entry dictionary

        Returns:
            Fixed entry dictionary
        """
        fixed = dict(entry)
        fields = OrderedDict(entry['fields'])

        # Classic BibTeX styles expect ASCII hyphens for page ranges.
        if 'pages' in fields and not isinstance(fields['pages'], _Macro):
            fields['pages'] = format_pages(fields['pages']).replace('\u2013', '--')
        if 'doi' in fields and not isinstance(fields['doi'], _Macro):
            fields['doi'] = normalize_doi(fields['doi'])
        if 'author' in fields and not isinstance(fields['author'], _Macro):
            fields['author'] = normalize_authors(fields['author'])

        fixed['fields'] = fields
        return fixed

    def deduplicate_entries(self, entries: List[Dict]) -> List[Dict]:
        """Group by DOI or identical metadata. Keys alone cannot identify a work."""
        groups = {}
        for entry in entries:
            fields = entry['fields']
            doi = normalize_doi(fields.get('doi', '')).casefold()
            if re.fullmatch(r'10\.\d{4,}/\S+', doi):
                identity = ('doi', doi)
            elif fields.get('title') and fields.get('year') and fields.get('author'):
                identity = ('fields', entry['type'], tuple(sorted(
                    (k, v, isinstance(v, _Macro)) for k, v in fields.items()
                )))
            else:
                identity = ('unknown', len(groups))
            groups.setdefault(identity, []).append(entry)

        unique_entries = []
        used = set()
        for group in groups.values():
            first = group[0]
            # When a key was reused for another paper, prefer an available
            # alias of this work. Unresolved conflicts are checked before saving.
            key = next((e['key'] for e in group if e['key'] not in used), first['key'])
            used.add(key)
            unique_entries.append({**first, 'key': key})
            if len(group) > 1:
                keys = ', '.join(e['key'] for e in group)
                print(f'Duplicates: {keys} -> {key} (first record retained)', file=sys.stderr)
        return unique_entries

    @staticmethod
    def _disambiguate_keys(entries: List[Dict]) -> List[Dict]:
        """Avoid both earlier assignments and later unsuffixed base keys."""
        out = []
        bases = {entry['key'] for entry in entries}
        counters = {}
        used = set()
        for entry in entries:
            base = key = entry['key']
            while key in used or (key != base and key in bases):
                count = counters.get(base, 0) + 1
                counters[base] = count
                suffix = chr(ord('a') + count) if count < 26 else str(count + 1)
                key = base + suffix
            used.add(key)
            out.append({**entry, 'key': key})
        return out

    def rekey_entries(self, entries: List[Dict], disambiguate: bool = True) -> List[Dict]:
        """Rewrite citation keys to this skill's shared scheme.

        Entries pulled from different sources arrive with different key
        conventions, which hides duplicates. Collisions between genuinely
        distinct papers get a suffix when disambiguate is True.
        """
        rekeyed = []
        for entry in entries:
            fields = entry['fields']
            base = citation_key(
                fields.get('author', ''),
                fields.get('year', ''),
                fields.get('title', ''),
            )
            updated = dict(entry)
            updated['key'] = base
            rekeyed.append(updated)
        return self._disambiguate_keys(rekeyed) if disambiguate else rekeyed

    def sort_entries(self, entries: List[Dict], sort_by: str = 'key', descending: bool = False) -> List[Dict]:
        """
        Sort entries by specified field.

        Args:
            entries: List of entry dictionaries
            sort_by: Field to sort by ('key', 'year', 'author', 'title')
            descending: Sort in descending order

        Returns:
            Sorted list of entries
        """
        def get_sort_key(entry: Dict) -> str:
            if sort_by == 'year':
                # Zero-pad so string comparison orders numerically, and push
                # undated entries to the end.
                year = entry['fields'].get('year', '')
                digits = re.sub(r'[^0-9]', '', year)
                return digits.zfill(4) if digits else '9999'
            if sort_by == 'author':
                author = entry['fields'].get('author', '')
                if not author:
                    return 'zzz'
                first = author.split(' and ')[0]
                if ',' in first:
                    return first.split(',')[0].strip().lower()
                words = first.split()
                return words[-1].lower() if words else 'zzz'
            if sort_by == 'title':
                return entry['fields'].get('title', '').lower()
            return entry['key'].lower()

        return sorted(entries, key=get_sort_key, reverse=descending)

    def format_file(self, filepath: str, output: Optional[str] = None,
                    deduplicate: bool = False, sort_by: Optional[str] = None,
                    descending: bool = False, fix_issues: bool = True,
                    rekey: bool = False) -> Optional[str]:
        """
        Format entire BibTeX file.

        Args:
            filepath: Input BibTeX file
            output: Output file, or None to return the formatted text
            deduplicate: Remove duplicates
            sort_by: Field to sort by
            descending: Sort in descending order
            fix_issues: Fix common formatting issues
            rekey: Rewrite citation keys to the shared scheme

        Returns:
            The formatted BibTeX text, or None when nothing was parsed.
        """
        print(f'Parsing {filepath}...', file=sys.stderr)
        # The document parser also returns @string/@preamble/@comment blocks and
        # anything it could not represent, so the rewrite never silently drops
        # them: they are re-emitted, or the write is refused below.
        entries, preserved, dropped = parse_bibtex_document_file(filepath)

        if dropped and output is None:
            print('Warning: partial preview only. Unrepresented input:', *dropped, sep='\n', file=sys.stderr)
        if dropped and output is not None:
            print('Error: refusing to write: input contains text this formatter '
                  'cannot represent and would delete:', file=sys.stderr)
            for snippet in dropped:
                print(f'  {snippet}', file=sys.stderr)
            print('Fix or remove those blocks, or run without --in-place/--output '
                  'to write the representable subset to stdout.', file=sys.stderr)
            return None

        if not entries:
            print('No entries found', file=sys.stderr)
            return None

        print(f'Found {len(entries)} entries', file=sys.stderr)

        # Fix common issues
        if fix_issues:
            print('Fixing common issues...', file=sys.stderr)
            entries = [self.fix_common_issues(e) for e in entries]

        if deduplicate:
            entries = self.deduplicate_entries(entries)
            if not rekey and len({e['key'] for e in entries}) < len(entries):
                print('Error: different records share a citation key. Resolve the collision '
                      'or use --rekey and review the manuscript references.', file=sys.stderr)
                return None
        if rekey:
            updated = self.rekey_entries(entries)
            for before, after in zip(entries, updated):
                print(f"Key: {before['key']} -> {after['key']}", file=sys.stderr)
            entries = updated

        # Sort
        if sort_by:
            print(f'Sorting by {sort_by}...', file=sys.stderr)
            entries = self.sort_entries(entries, sort_by, descending)

        # Format entries
        print('Formatting entries...', file=sys.stderr)
        formatted_entries = [self.format_entry(e) for e in entries]
        parts = preserved + formatted_entries
        output_content = '\n\n'.join(parts) + '\n'

        if output is None:
            return output_content

        target = Path(output).resolve()
        pending = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', dir=target.parent, delete=False,
                                             encoding='utf-8', newline='\n') as f:
                pending = Path(f.name)
                f.write(output_content)
            if target.exists():
                shutil.copymode(target, pending)
            os.replace(pending, target)
            print(f'Successfully wrote {len(entries)} entries to {output}', file=sys.stderr)
        except OSError as e:
            print(f'Error writing file: {e}', file=sys.stderr)
            sys.exit(1)
        finally:
            if pending is not None and pending.exists():
                pending.unlink()

        return output_content


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description='Format, clean, sort, and deduplicate BibTeX files',
        epilog='Example: python format_bibtex.py references.bib -o clean.bib --deduplicate --sort year'
    )

    parser.add_argument(
        'file',
        help='BibTeX file to format'
    )

    parser.add_argument(
        '-o', '--output',
        help='Write the result to this file'
    )

    parser.add_argument(
        '--in-place',
        action='store_true',
        help='Overwrite the input file (mutually exclusive with --output)'
    )

    parser.add_argument(
        '--deduplicate', '--remove-duplicates',
        dest='deduplicate',
        action='store_true',
        help='Keep first record per DOI or exact author/year/title-bearing metadata match'
    )

    parser.add_argument(
        '--rekey',
        action='store_true',
        help="Rewrite citation keys to this skill's shared scheme after deduplicating"
    )

    parser.add_argument(
        '--sort',
        choices=['key', 'year', 'author', 'title'],
        help='Sort entries by field'
    )

    parser.add_argument(
        '--descending',
        action='store_true',
        help='Sort in descending order'
    )

    parser.add_argument(
        '--no-fix',
        action='store_true',
        help='Do not fix common issues'
    )

    args = parser.parse_args()

    if args.output and args.in_place:
        parser.error('--output and --in-place are mutually exclusive')

    if not Path(args.file).is_file():
        print(f'Error: Input file not found: {args.file}', file=sys.stderr)
        sys.exit(1)

    if args.output and Path(args.output).exists() and Path(args.output).samefile(args.file):
        parser.error('output points to the input file. Use --in-place for a reviewed update.')

    destination = args.file if args.in_place else args.output

    # Format file
    formatter = BibTeXFormatter()
    result = formatter.format_file(
        args.file,
        output=destination,
        deduplicate=args.deduplicate,
        sort_by=args.sort,
        descending=args.descending,
        fix_issues=not args.no_fix,
        rekey=args.rekey,
    )

    if result is None:
        sys.exit(1)

    # Without a destination the input is left alone and the result goes to
    # stdout, so a mistaken invocation cannot destroy a bibliography.
    if destination is None:
        print(result, end='')


if __name__ == '__main__':
    main()
