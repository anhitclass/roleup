import { useEffect, useMemo, useState, type ReactNode } from "react";

import { useFetch } from "../lib/hooks";
import type { Query } from "../lib/api";
import { num } from "../lib/format";
import type { Page } from "../lib/types";
import { Button, Empty, ErrorBox, Select, TextInput } from "./ui";

export type Column<T> = {
  key: string;
  header: string;
  /** reload: row par action ke baad table dobara load karne ke liye */
  render: (row: T, reload: () => void) => ReactNode;
  align?: "right" | "center";
  width?: string;
  hideOnMobile?: boolean;
};

export type FilterDef = { param: string; label: string; options: { value: string | number; label: string }[] };

type Props<T extends { id: number | string }> = {
  endpoint: string;
  columns: Column<T>[];
  filters?: FilterDef[];
  sortOptions?: { value: string; label: string }[];
  searchPlaceholder?: string;
  /** false: jis API me search nahi hai, wahan search box mat dikhao */
  searchable?: boolean;
  baseQuery?: Query;
  initialFilters?: Record<string, string>;
  /** Red margin me kya likha jaye (default: row number) */
  margin?: (row: T, index: number) => ReactNode;
  onRowClick?: (row: T) => void;
  actions?: (row: T, reload: () => void) => ReactNode;
  bulkActions?: (ids: (number | string)[], reload: () => void, clear: () => void) => ReactNode;
  emptyText?: ReactNode;
  toolbarExtra?: ReactNode;
  reloadKey?: number;
  pageSize?: number;
  caption?: string;
};

/**
 * Register jaisi table: upar search + filters, bayen laal margin me row number,
 * neeche pages. Reload ke dauraan purani rows halki dikhti rehti hain (koi jhatka nahi).
 */
export function DataTable<T extends { id: number | string }>({
  endpoint,
  columns,
  filters = [],
  sortOptions,
  searchPlaceholder = "Search…",
  searchable = true,
  baseQuery,
  initialFilters = {},
  margin,
  onRowClick,
  actions,
  bulkActions,
  emptyText = "Nothing here yet.",
  toolbarExtra,
  reloadKey = 0,
  pageSize = 25,
  caption,
}: Props<T>) {
  const [page, setPage] = useState(1);
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [values, setValues] = useState<Record<string, string>>(initialFilters);
  const [ordering, setOrdering] = useState(sortOptions?.[0]?.value ?? "");
  const [selected, setSelected] = useState<Set<number | string>>(new Set());

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setSearch(searchInput.trim());
      setPage(1);
    }, 300);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  const query = useMemo<Query>(
    () => ({ ...baseQuery, ...values, search, ordering, page, page_size: pageSize, _r: reloadKey || undefined }),
    [baseQuery, values, search, ordering, page, pageSize, reloadKey],
  );
  const { data, error, loading, reload } = useFetch<Page<T>>(endpoint, query);
  const rows = data?.results ?? [];
  const start = data ? (data.page - 1) * pageSize : 0;

  const setFilter = (param: string, value: string) => {
    setValues((current) => ({ ...current, [param]: value }));
    setPage(1);
    setSelected(new Set());
  };

  const toggleRow = (id: number | string) =>
    setSelected((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  const allOnPage = rows.length > 0 && rows.every((row) => selected.has(row.id));

  return (
    <div className="data-table">
      <div className="toolbar">
        {searchable ? (
          <TextInput
            type="search"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder={searchPlaceholder}
            aria-label="Search"
            className="toolbar-search"
          />
        ) : null}
        {filters.map((filter) => (
          <Select
            key={filter.param}
            aria-label={filter.label}
            value={values[filter.param] ?? ""}
            onChange={(event) => setFilter(filter.param, event.target.value)}
            options={filter.options}
            placeholder={filter.label}
          />
        ))}
        {sortOptions ? (
          <Select aria-label="Sort" value={ordering} onChange={(event) => setOrdering(event.target.value)} options={sortOptions} />
        ) : null}
        {toolbarExtra}
      </div>

      {bulkActions && selected.size > 0 ? (
        <div className="bulk-bar">
          <span>{num(selected.size)} selected</span>
          {bulkActions([...selected], reload, () => setSelected(new Set()))}
        </div>
      ) : null}

      {error ? <ErrorBox message={error} onRetry={reload} /> : null}

      <div className={`sheet sheet--ruled${loading && data ? " is-loading" : ""}`}>
        <table className="register">
          {caption ? <caption className="sr-only">{caption}</caption> : null}
          <thead>
            <tr>
              <th className="margin-cell" scope="col">
                {bulkActions ? (
                  <input
                    type="checkbox"
                    aria-label="Select all rows on this page"
                    checked={allOnPage}
                    onChange={() =>
                      setSelected(allOnPage ? new Set() : new Set(rows.map((row) => row.id)))
                    }
                  />
                ) : (
                  <span className="sr-only">#</span>
                )}
              </th>
              {columns.map((column) => (
                <th
                  key={column.key}
                  scope="col"
                  style={column.width ? { width: column.width } : undefined}
                  className={`${column.align ? `align-${column.align}` : ""}${column.hideOnMobile ? " hide-sm" : ""}`}
                >
                  {column.header}
                </th>
              ))}
              {actions ? (
                <th scope="col" className="actions-cell">
                  <span className="sr-only">Actions</span>
                </th>
              ) : null}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, index) => (
              <tr
                key={row.id}
                className={`${onRowClick ? "is-clickable" : ""}${selected.has(row.id) ? " is-selected" : ""}`}
                onClick={onRowClick ? () => onRowClick(row) : undefined}
                onKeyDown={
                  onRowClick
                    ? (event) => {
                        if (event.key === "Enter") onRowClick(row);
                      }
                    : undefined
                }
                tabIndex={onRowClick ? 0 : undefined}
              >
                <td className="margin-cell">
                  {bulkActions ? (
                    <input
                      type="checkbox"
                      aria-label="Select this row"
                      checked={selected.has(row.id)}
                      onClick={(event) => event.stopPropagation()}
                      onChange={() => toggleRow(row.id)}
                    />
                  ) : margin ? (
                    margin(row, start + index)
                  ) : (
                    <span className="margin-num">{start + index + 1}</span>
                  )}
                </td>
                {columns.map((column) => (
                  <td key={column.key} className={`${column.align ? `align-${column.align}` : ""}${column.hideOnMobile ? " hide-sm" : ""}`}>
                    {column.render(row, reload)}
                  </td>
                ))}
                {actions ? (
                  <td className="actions-cell" onClick={(event) => event.stopPropagation()}>
                    <div className="row-actions">{actions(row, reload)}</div>
                  </td>
                ) : null}
              </tr>
            ))}
          </tbody>
        </table>
        {!loading && !error && rows.length === 0 ? <Empty>{emptyText}</Empty> : null}
        {loading && !data ? <p className="loading">Loading…</p> : null}
      </div>

      {data && data.pages > 1 ? (
        <nav className="pager" aria-label="Pages">
          <span>
            {num(start + 1)}–{num(start + rows.length)} / {num(data.count)}
          </span>
          <Button kind="ghost" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
            Previous
          </Button>
          <Button kind="ghost" disabled={page >= data.pages} onClick={() => setPage((p) => p + 1)}>
            Next
          </Button>
        </nav>
      ) : data ? (
        <p className="pager-count">{num(data.count)} total</p>
      ) : null}
    </div>
  );
}
